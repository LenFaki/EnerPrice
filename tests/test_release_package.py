"""Installable HACS archive and draft-first publication failure regressions."""

import hashlib
import json
import subprocess
import zipfile
from pathlib import Path

import pytest

from scripts import release
from tests.test_release import context, runner


@pytest.fixture
def repository(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    root.mkdir()
    monkeypatch.chdir(root)
    subprocess.run(["git", "init", "-q"], check=True)
    component = root / release.INTEGRATION_DIRECTORY
    (component / "translations").mkdir(parents=True)
    files = {
        "__init__.py": "# committed entry point\n",
        "manifest.json": json.dumps({"domain": "nl_day_ahead_prices", "version": "2.7.3"}),
        "strings.json": "{}\n", "translations/nl.json": '{"title":"EnerPrice"}\n',
        "advisor_worker.py": "# installed worker\n", "supplier_tariffs.json": "{}\n",
    }
    for name, contents in files.items():
        (component / name).write_text(contents)
    (root / "LICENSE").write_text("MIT license\n")
    (root / "private-local.txt").write_text("never ship unrelated files")

    def commit():
        subprocess.run(["git", "add", "."], check=True)
        subprocess.run(["git", "-c", "user.name=Packaging test", "-c", "user.email=test@example.invalid",
                        "commit", "-qm", "fixture"], check=True)
        return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()

    return root, component, files, commit


def test_exact_commit_flat_install_and_untracked_files_excluded(repository, tmp_path):
    root, component, files, commit = repository
    sha = commit()
    # A dirty checkout must not contaminate the release's version or file bytes.
    (component / "__init__.py").write_text("wrong local entry point")
    (component / "private.py").write_text("untracked secret")
    (component / "__pycache__").mkdir()
    (component / "__pycache__/bad.pyc").write_bytes(b"bytecode")
    archive = tmp_path / release.INSTALL_ASSET
    release.build_install_zip(sha, archive, "2.7.3")
    with zipfile.ZipFile(archive) as installed:
        assert set(installed.namelist()) == set(files) | {"LICENSE"}
        # Same flat extraction performed by HACS, into the domain directory.
        target = tmp_path / "ha/custom_components/nl_day_ahead_prices"
        installed.extractall(target)
        for name, contents in files.items():
            assert (target / name).read_bytes() == contents.encode()
        assert (target / "LICENSE").read_bytes() == b"MIT license\n"
        assert not (target / "custom_components").exists()
        assert not (target / "nl_day_ahead_prices").exists()
        assert installed.testzip() is None
    duplicate = tmp_path / "repeat.zip"
    release.build_install_zip(sha, duplicate, "2.7.3")
    assert duplicate.read_bytes() == archive.read_bytes()
    assert not (root / "nl_day_ahead_prices.zip").exists()


@pytest.mark.parametrize("kind", ["symlink", "bytecode", "missing_manifest", "wrong_domain", "wrong_version"])
def test_invalid_packages_fail_before_output(repository, tmp_path, kind):
    _, component, _, commit = repository
    if kind == "symlink":
        (component / "external.py").symlink_to("../../outside.py")
    elif kind == "bytecode":
        (component / "cached.pyc").write_bytes(b"bytecode")
    elif kind == "missing_manifest":
        (component / "manifest.json").unlink()
    else:
        (component / "manifest.json").write_text(json.dumps({
            "domain": "wrong" if kind == "wrong_domain" else "nl_day_ahead_prices",
            "version": "2.7.2" if kind == "wrong_version" else "2.7.3",
        }))
    archive = tmp_path / "must-not-exist.zip"
    with pytest.raises(ValueError):
        release.build_install_zip(commit(), archive, "2.7.3")
    assert not archive.exists()


def test_real_committed_integration_is_complete_and_license_is_preserved(tmp_path):
    sha = release.run("git", "rev-parse", "HEAD")
    version = release.manifest_version(release.run("git", "show", f"{sha}:{release.MANIFEST}"))
    archive = tmp_path / release.INSTALL_ASSET
    release.build_install_zip(sha, archive, version)
    names = subprocess.check_output(
        ["git", "ls-tree", "-r", "--name-only", f"{sha}:{release.INTEGRATION_DIRECTORY}"], text=True,
    ).splitlines()
    with zipfile.ZipFile(archive) as installed:
        assert set(installed.namelist()) == set(names) | {"LICENSE"}
        for name in names:
            expected = subprocess.check_output(["git", "show", f"{sha}:{release.INTEGRATION_DIRECTORY}/{name}"])
            assert installed.read(name) == expected
        assert installed.read("LICENSE") == subprocess.check_output(["git", "show", f"{sha}:LICENSE"])
        assert {"advisor_worker.py", "advisor_process.py", "translations/nl.json",
                "translations/en.json", "supplier_tariffs.json"} <= set(names)


def zip_runner(monkeypatch, *, broken=None, version="2.7.3"):
    context(monkeypatch)
    calls = runner(monkeypatch, version=version)
    original = release.run
    built = []

    def build(sha, archive, expected_version):
        if broken == "build":
            raise ValueError("Bad package")
        assert sha == "a" * 40 and expected_version == version
        archive.write_bytes(b"verified zip bytes")
        built.append(archive)

    def run(*args):
        if args[:2] == ("git", "show") and args[2].endswith(":hacs.json"):
            calls.append(args)
            return json.dumps({"zip_release": True, "filename": release.INSTALL_ASSET})
        if args[:2] == ("gh", "api") and (args[2] == f"repos/{release.REPOSITORY}/releases/123"
                                              or (args[2] == "--paginate" and built)):
            calls.append(args)
            asset = {"name": release.INSTALL_ASSET, "state": "uploaded", "size": built[0].stat().st_size,
                     "digest": "sha256:" + hashlib.sha256(built[0].read_bytes()).hexdigest()}
            if broken == "size":
                asset["size"] += 1
            elif broken == "digest":
                asset["digest"] = "sha256:wrong"
            if broken == "state":
                asset["state"] = "starter"
            assets = [] if broken == "missing" else [asset, asset] if broken == "duplicate" else [asset]
            draft = {"id": 123, "tag_name": f"v{version}", "target_commitish": "a" * 40,
                     "draft": broken != "published", "assets": assets}
            return json.dumps([[{**draft, "draft": True}]]) if args[2] == "--paginate" else json.dumps(draft)
        if args[:3] == ("gh", "release", "create") and broken == "upload":
            calls.append(args)
            raise subprocess.CalledProcessError(1, args)
        return original(*args)

    monkeypatch.setattr(release, "run", run)
    monkeypatch.setattr(release, "build_install_zip", build)
    return calls, built


@pytest.mark.parametrize("version,latest", [("2.7.3", "true"), ("2.7.3-beta.1", "false")])
def test_upload_complete_draft_then_publish_with_correct_release_state(monkeypatch, version, latest):
    calls, built = zip_runner(monkeypatch, version=version)
    release.execute(publish=True)
    create = next(call for call in calls if call[:3] == ("gh", "release", "create"))
    assert "--draft" in create
    assert str(built[0]) in create
    assert "--latest=false" in create
    assert ("--prerelease" in create) == (latest == "false")
    check = next(call for call in calls if call[:2] == ("gh", "api") and call[2].endswith("/releases/123"))
    edit = calls[-1]
    assert edit[:4] == ("gh", "api", "--method", "PATCH")
    assert "draft=false" in edit and f"make_latest={latest}" in edit
    assert not any("/releases/tags/" in str(call) for call in calls)
    assert calls.index(create) < calls.index(check) < calls.index(edit)
    assert not any("--clobber" in call or "--force" in call for call in calls)
    assert not built[0].exists()  # temporary archive cleaned after publication


@pytest.mark.parametrize("broken", ["build", "upload", "missing", "size", "digest", "state", "duplicate", "published"])
def test_failed_package_or_upload_never_publishes_incomplete_release(monkeypatch, broken):
    calls, _ = zip_runner(monkeypatch, broken=broken)
    with pytest.raises((ValueError, subprocess.CalledProcessError)):
        release.execute(publish=True)
    assert not any(call[:4] == ("gh", "api", "--method", "PATCH") for call in calls)
    if broken == "build":
        assert not any(call[:2] in {("git", "tag"), ("git", "push")} for call in calls)


def test_zip_dry_run_does_not_build_or_upload(monkeypatch):
    calls, built = zip_runner(monkeypatch)
    release.execute()
    assert not built
    assert not any(call[:3] == ("gh", "release", "create") for call in calls)


def test_hacs_selects_the_exact_installation_asset():
    root = Path(__file__).parents[1]
    hacs = json.loads((root / "hacs.json").read_text())
    assert hacs["zip_release"] is True
    assert hacs["filename"] == release.INSTALL_ASSET
    assert hacs["content_in_root"] is False


def test_new_draft_lookup_tolerates_brief_collection_delay(monkeypatch):
    draft = {"id": 123, "tag_name": "v2.7.5", "target_commitish": "a" * 40, "draft": True}
    pages = iter([[], [], [draft]])
    sleeps = []
    calls = []
    monkeypatch.setattr(release, "github_releases", lambda: next(pages))
    monkeypatch.setattr(release.time, "sleep", sleeps.append)
    monkeypatch.setattr(release, "run", lambda *args: calls.append(args) or json.dumps(draft))
    assert release.draft_for_commit("v2.7.5", "a" * 40) == draft
    assert sleeps == [2, 4]
    assert calls == [("gh", "api", f"repos/{release.REPOSITORY}/releases/123")]


def test_absent_draft_lookup_is_bounded_and_never_mutates(monkeypatch):
    sleeps = []
    monkeypatch.setattr(release, "github_releases", lambda: [])
    monkeypatch.setattr(release.time, "sleep", sleeps.append)
    monkeypatch.setattr(release, "run", lambda *args: pytest.fail("Absent lookup must not publish or create"))
    with pytest.raises(ValueError):
        release.draft_for_commit("v2.7.5", "a" * 40)
    assert sleeps == [2, 4, 8]


@pytest.mark.parametrize("broken", ["target", "duplicate", "id"])
def test_conflicting_draft_fails_immediately_without_retry_or_mutation(monkeypatch, broken):
    draft = {"id": 123, "tag_name": "v2.7.5", "target_commitish": "a" * 40, "draft": True}
    if broken == "target":
        draft["target_commitish"] = "b" * 40
    elif broken == "id":
        draft["id"] = "123"
    monkeypatch.setattr(release, "github_releases", lambda: [draft, draft] if broken == "duplicate" else [draft])
    monkeypatch.setattr(release.time, "sleep", lambda seconds: pytest.fail("Conflict must not be retried"))
    monkeypatch.setattr(release, "run", lambda *args: pytest.fail("Conflict must not mutate release"))
    with pytest.raises(ValueError):
        release.draft_for_commit("v2.7.5", "a" * 40)


@pytest.mark.parametrize("broken", [None, "tag", "payload", "notes", "digest", "target", "public"])
def test_explicit_recovery_requires_unchanged_payload_and_verified_upload(monkeypatch, broken):
    calls = []
    source, tested = "b" * 40, "a" * 40
    contents = b"verified zip bytes"
    draft = {"id": 123, "tag_name": "v2.7.3", "target_commitish": source,
             "draft": True, "body": "reviewed notes", "assets": [{
                 "name": release.INSTALL_ASSET, "state": "uploaded", "size": len(contents),
                 "digest": "sha256:" + hashlib.sha256(contents).hexdigest(),
             }]}
    if broken == "notes":
        draft["body"] = "unreviewed text"
    elif broken == "digest":
        draft["assets"][0]["digest"] = "sha256:wrong"
    elif broken == "target":
        draft["target_commitish"] = tested
    elif broken == "public":
        draft["draft"] = False

    def run(*args):
        calls.append(args)
        if args[:2] == ("git", "rev-parse"):
            return tested if broken == "tag" else source
        if args[:2] == ("git", "diff"):
            if broken == "payload":
                raise subprocess.CalledProcessError(1, args)
            assert release.INTEGRATION_DIRECTORY in args and "LICENSE" in args and "hacs.json" in args
        if args[:2] == ("git", "show"):
            return "reviewed notes"
        if args[:2] == ("gh", "api") and args[2].endswith("/releases/123"):
            return json.dumps(draft)
        return ""

    def build(sha, archive, version):
        assert sha == source and version == "2.7.3"
        archive.write_bytes(contents)

    monkeypatch.setattr(release, "run", run)
    monkeypatch.setattr(release, "build_install_zip", build)
    if broken:
        with pytest.raises((ValueError, subprocess.CalledProcessError)):
            release.recover_verified_draft(tested, source, "2.7.3", "123")
    else:
        release.recover_verified_draft(tested, source, "2.7.3", "123")
    assert any(call[:4] == ("gh", "api", "--method", "PATCH") for call in calls) is (broken is None)
    assert not any(call[:2] in {("git", "tag"), ("git", "push")} for call in calls)
