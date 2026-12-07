"""Conservative release decision and official Git/gh publication tooling.

No source writes. Default execution is dry-run; CI passes --publish only after
the test job succeeds. All subprocess failures abort before subsequent writes.
"""

from __future__ import annotations

# ruff: noqa: T201 -- explicit release decision logs belong in Actions output.
import argparse
import hashlib
import io
import json
import os
import re
import stat
import subprocess
import tempfile
import time
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any

MANIFEST = "custom_components/nl_day_ahead_prices/manifest.json"
REPOSITORY = "LenFaki/EnerPrice"
INSTALL_ASSET = "nl_day_ahead_prices.zip"
INTEGRATION_DIRECTORY = "custom_components/nl_day_ahead_prices"
SEMVER = re.compile(
    r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
    r"(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
    r"(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
)


def version_key(version: str) -> tuple:
    """SemVer precedence: numeric components, prerelease identifiers, no build metadata."""
    match = SEMVER.fullmatch(version) if isinstance(version, str) else None
    if match is None:
        raise ValueError(f"Invalid semantic version: {version!r}")
    major, minor, patch, prerelease, _ = match.groups()
    identifiers = []
    for item in prerelease.split(".") if prerelease else []:
        if item.isdigit() and len(item) > 1 and item.startswith("0"):
            raise ValueError("Numeric prerelease identifiers cannot have leading zeroes")
        identifiers.append((0, int(item)) if item.isdigit() else (1, item))
    return int(major), int(minor), int(patch), prerelease is None, tuple(identifiers)


def manifest_version(text: str) -> str:
    version = json.loads(text)["version"]
    version_key(version)
    return version


def release_decision(version: str, releases: list[dict[str, Any]], tag_exists: bool) -> tuple[bool, str]:
    candidate = version_key(version)
    tag = f"v{version}"
    if tag_exists or any(item["tag_name"] == tag for item in releases):
        return False, f"EnerPrice {tag} tag/release already exists - nothing to do."
    stable = []
    published = []
    for item in releases:
        if item["draft"]:
            continue
        name = item["tag_name"]
        key = version_key(name.removeprefix("v"))
        published.append((key, name))
        if not item["prerelease"] and key[3]:
            stable.append((key, name))
    latest = max(stable, default=None)
    print(f"Latest stable release: {latest[1] if latest else 'none'}")
    if latest and candidate < latest[0]:
        raise ValueError(f"Manifest version {version} is older than latest release {latest[1]} - refusing release.")
    if latest and candidate == latest[0]:
        return False, "Equivalent version already released - nothing to do."
    # Prevent publishing an older prerelease too, even when stable is further behind.
    newest = max(published, default=None)
    if newest and candidate < newest[0]:
        raise ValueError(f"Version {version} is older than published version {newest[1]} - refusing release.")
    if newest and candidate == newest[0]:
        return False, "Equivalent version already published - nothing to do."
    return True, "Release required: yes"


def run(*args: str) -> str:
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout.strip()


def build_install_zip(sha: str, destination: Path, version: str) -> None:
    """Package the committed integration at ZIP root, as HACS extracts it.

    Git supplies the file list and bytes: ignored/untracked local files cannot
    leak into a release. Normalize metadata so identical inputs are reproducible.
    Reject links and unsafe members rather than publishing an incomplete package.
    """
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError("Packaging requires an exact commit SHA")
    archive = subprocess.run(
        ["git", "archive", "--format=zip", f"{sha}:{INTEGRATION_DIRECTORY}"],
        check=True, capture_output=True,
    ).stdout
    files = {}
    with zipfile.ZipFile(io.BytesIO(archive)) as source:
        for member in source.infolist():
            path = PurePosixPath(member.filename)
            if (path.is_absolute() or ".." in path.parts or "\\" in member.filename
                    or stat.S_ISLNK(member.external_attr >> 16)):
                raise ValueError("Unsafe integration archive member")
            if ("__pycache__" in path.parts or ".git" in path.parts
                    or path.suffix in {".pyc", ".pyo"} or path.name == ".DS_Store"):
                raise ValueError("Generated or private file tracked inside integration")
            if not member.is_dir():
                if member.filename in files:
                    raise ValueError("Duplicate archive member")
                files[member.filename] = source.read(member)
    if not {"__init__.py", "manifest.json", "strings.json"} <= files.keys():
        raise ValueError("Missing required integration files at ZIP root")
    manifest = json.loads(files["manifest.json"])
    if manifest.get("domain") != "nl_day_ahead_prices" or manifest_version(files["manifest.json"]) != version:
        raise ValueError("Package domain/version does not match the release")
    files["LICENSE"] = subprocess.run(
        ["git", "show", f"{sha}:LICENSE"], check=True, capture_output=True,
    ).stdout
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as target:
        for name, contents in sorted(files.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            target.writestr(info, contents)
    with zipfile.ZipFile(destination) as installed:
        if installed.testzip() is not None:
            raise ValueError("Installation ZIP failed integrity validation")


def verify_uploaded_zip(release: dict[str, Any], archive: Path) -> None:
    """Check GitHub acknowledged the complete asset before making it public."""
    if release.get("draft") is not True:
        raise ValueError("Expected an unpublished draft release")
    assets = [asset for asset in release.get("assets", []) if asset.get("name") == INSTALL_ASSET]
    if len(assets) != 1:
        raise ValueError("Expected exactly one installation ZIP on draft release")
    asset = assets[0]
    if asset.get("state") != "uploaded" or asset.get("size") != archive.stat().st_size:
        raise ValueError("Installation ZIP upload is incomplete")
    if digest := asset.get("digest"):
        expected = "sha256:" + hashlib.sha256(archive.read_bytes()).hexdigest()
        if digest != expected:
            raise ValueError("Uploaded installation ZIP digest mismatch")


def github_releases() -> list[dict[str, Any]]:
    """List drafts as well: GitHub's by-tag endpoint excludes unpublished drafts."""
    pages = json.loads(run("gh", "api", "--paginate", "--slurp", f"repos/{REPOSITORY}/releases?per_page=100"))
    return [release for page in pages for release in page]


def draft_for_commit(tag: str, sha: str) -> dict[str, Any]:
    # A just-created draft may not appear in the collection immediately. Retry
    # only absence, never ambiguity or a conflicting target; do not create again.
    for attempt in range(4):
        matches = [item for item in github_releases()
                   if item.get("tag_name") == tag and item.get("draft") is True]
        if matches:
            if (len(matches) != 1 or type(matches[0].get("id")) is not int
                    or matches[0].get("target_commitish") != sha):
                raise ValueError("Expected exactly one draft for the tested commit")
            return json.loads(run("gh", "api", f"repos/{REPOSITORY}/releases/{matches[0]['id']}"))
        if attempt < 3:
            time.sleep(2 ** (attempt + 1))
    raise ValueError("Expected exactly one draft for the tested commit")


def publish_verified_draft(draft: dict[str, Any], asset: Path, tag: str, sha: str, stable: bool) -> None:
    if (type(draft.get("id")) is not int or draft.get("tag_name") != tag
            or draft.get("target_commitish") != sha):
        raise ValueError("Draft tag/target does not match the packaged commit")
    verify_uploaded_zip(draft, asset)
    # Address drafts by ID. The public by-tag route is unavailable until publish.
    print(run("gh", "api", "--method", "PATCH", f"repos/{REPOSITORY}/releases/{draft['id']}",
              "--field", "draft=false", "--raw-field", f"make_latest={'true' if stable else 'false'}",
              "--jq", ".html_url"))


def recover_verified_draft(sha: str, source: str, version: str, release_id: str) -> None:
    """Explicit recovery, only when the delivered payload and notes are unchanged."""
    if not release_id.isdecimal() or not re.fullmatch(r"[0-9a-f]{40}", source):
        raise ValueError("Invalid draft recovery identity")
    tag = f"v{version}"
    if run("git", "rev-parse", f"refs/tags/{tag}^{{commit}}") != source:
        raise ValueError("Recovery tag does not match the original source")
    run("git", "diff", "--exit-code", source, sha, "--", INTEGRATION_DIRECTORY,
        "hacs.json", "LICENSE", f"docs/releases/{tag}.md")
    draft = json.loads(run("gh", "api", f"repos/{REPOSITORY}/releases/{release_id}"))
    if draft.get("id") != int(release_id):
        raise ValueError("Recovery release identity mismatch")
    notes = run("git", "show", f"{source}:docs/releases/{tag}.md")
    if draft.get("body", "").strip() != notes.strip():
        raise ValueError("Recovery release notes changed")
    if not all(asset.get("digest") for asset in draft.get("assets", [])):
        raise ValueError("Recovery requires server-side upload digests")
    with tempfile.TemporaryDirectory(prefix="enerprice-recovery-") as temporary:
        archive = Path(temporary) / INSTALL_ASSET
        build_install_zip(source, archive, version)
        publish_verified_draft(draft, archive, tag, source, version_key(version)[3])


def validate_context(env: dict[str, str]) -> str:
    if env.get("GITHUB_REPOSITORY") != REPOSITORY or env.get("GITHUB_REF") != "refs/heads/main":
        raise ValueError("Releases are restricted to the upstream main branch")
    if env.get("GITHUB_EVENT_NAME") not in {"push", "workflow_dispatch"} or env.get("CI_RESULT") != "success":
        raise ValueError("Successful CI on main is required")
    sha = env.get("GITHUB_SHA", "")
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise ValueError("Missing exact tested commit SHA")
    return sha


def automatic_change_required(event: str, version: str, previous_manifest: str | None) -> bool:
    if event == "workflow_dispatch":
        return True
    if event != "push" or previous_manifest is None:
        raise ValueError("Cannot establish previous manifest; use explicit manual recovery")
    return manifest_version(previous_manifest) != version


def execute(*, publish: bool = False) -> None:
    sha = validate_context(dict(os.environ))
    if run("git", "rev-parse", "HEAD") != sha:
        raise ValueError("Checkout does not match tested commit")
    run("git", "fetch", "origin", "main")
    run("git", "merge-base", "--is-ancestor", sha, "FETCH_HEAD")
    version = manifest_version(run("git", "show", f"{sha}:{MANIFEST}"))
    tag = f"v{version}"
    print(f"EnerPrice manifest version: {version}\nExpected tag: {tag}\nCI commit: {sha}")
    if recovery := os.environ.get("RECOVER_DRAFT_RELEASE"):
        if not publish or os.environ["GITHUB_EVENT_NAME"] != "push":
            raise ValueError("Explicit draft recovery requires a tested main push")
        recover_verified_draft(sha, os.environ.get("BEFORE_SHA", ""), version, recovery)
        return
    previous = None
    event = os.environ["GITHUB_EVENT_NAME"]
    if event == "push":
        before = os.environ.get("BEFORE_SHA", "")
        if not re.fullmatch(r"[0-9a-f]{40}", before) or before == "0" * 40:
            raise ValueError("No valid pre-push commit; use explicit manual recovery")
        previous = run("git", "show", f"{before}:{MANIFEST}")
    if not automatic_change_required(event, version, previous):
        print("Release required: no - manifest version unchanged in this push.")
        return
    # Pagination is essential: old releases/drafts must also prevent duplicates.
    releases = github_releases()
    exists = bool(run("git", "ls-remote", "--tags", "origin", f"refs/tags/{tag}"))
    required, reason = release_decision(version, releases, exists)
    print(reason)
    if not required or not publish:
        if required:
            print("Dry-run: no tag or release created.")
        return
    command = ["gh", "release", "create", tag, "--repo", REPOSITORY,
               "--verify-tag", "--target", sha, "--title", f"EnerPrice {tag}"]
    # Prefer maintainer-reviewed, bilingual release notes committed with the tested
    # version. Read from the exact tested commit, not a moving working-tree file.
    notes_path = f"docs/releases/{tag}.md"
    try:
        notes = run("git", "show", f"{sha}:{notes_path}")
    except subprocess.CalledProcessError as error:
        if error.returncode not in (128,):
            raise
        # Older versions have no curated release notes.
        command.append("--generate-notes")
    else:
        if not notes.strip() or "## English" not in notes or "## Nederlands" not in notes:
            raise ValueError(f"Release notes {notes_path} must include English and Nederlands sections")
        command.extend(["--notes-file", notes_path])
    hacs = json.loads(run("git", "show", f"{sha}:hacs.json"))
    zipped = hacs.get("zip_release", False)
    if type(zipped) is not bool or (zipped and hacs.get("filename") != INSTALL_ASSET):
        raise ValueError("HACS ZIP filename does not match the installation asset")
    stable = version_key(version)[3]
    with tempfile.TemporaryDirectory(prefix="enerprice-release-") as temporary:
        asset = Path(temporary) / INSTALL_ASSET
        if zipped:
            # Validate the archive BEFORE publishing a tag. Upload as part of a
            # draft release: users must never see a ZIP release without its ZIP.
            build_install_zip(sha, asset, version)
            command.extend([str(asset), "--draft", "--latest=false"])
            if not stable:
                command.append("--prerelease")
        elif stable:
            command.append("--latest=true")
        else:
            command.extend(["--prerelease", "--latest=false"])
        # No force/clobber flags: existing releases and counters are preserved.
        run("git", "tag", tag, sha)
        run("git", "push", "origin", f"refs/tags/{tag}:refs/tags/{tag}")
        print(run(*command))
        if zipped:
            publish_verified_draft(draft_for_commit(tag, sha), asset, tag, sha, stable)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--package", type=Path, help="Build/verify a local install ZIP without publishing")
    parser.add_argument("--ref", default="HEAD", help="Git ref for --package (resolved to an exact commit)")
    args = parser.parse_args()
    if args.publish and args.package:
        parser.error("--package and --publish cannot be combined")
    try:
        if args.package:
            package_sha = run("git", "rev-parse", "--verify", f"{args.ref}^{{commit}}")
            package_version = manifest_version(run("git", "show", f"{package_sha}:{MANIFEST}"))
            build_install_zip(package_sha, args.package, package_version)
            print(f"Verified install ZIP for {package_version}: {args.package}")
        else:
            execute(publish=args.publish)
    except (ValueError, KeyError, subprocess.CalledProcessError) as error:
        # Do not echo subprocess stderr or environment values containing credentials.
        raise SystemExit(f"Release blocked: {error}") from None
