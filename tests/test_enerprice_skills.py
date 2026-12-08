"""Validate distributable skill references and execute the shipped chart generator."""

import json
import re
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).parents[1]
SKILLS = ROOT / "skills"


@pytest.mark.parametrize("name", ["enerprice-install", "enerprice-sensors", "enerprice-apexcharts"])
def test_skill_package_is_self_contained(name):
    folder = SKILLS / name
    text = (folder / "SKILL.md").read_text()
    metadata = yaml.safe_load(text.split("---", 2)[1])
    assert metadata.keys() == {"name", "description"}
    assert metadata["name"] == name and metadata["description"].strip()
    assert "TODO" not in text
    interface = yaml.safe_load((folder / "agents/openai.yaml").read_text())["interface"]
    assert 25 <= len(interface["short_description"]) <= 64
    assert f"${name}" in interface["default_prompt"]
    for path in folder.rglob("*.md"):
        for target in re.findall(r"\]\(([^)]+)\)", path.read_text()):
            if target.startswith(("https://", "#")):
                continue
            resolved = (path.parent / target.split("#", 1)[0]).resolve()
            assert resolved.is_relative_to(folder.resolve()), (path, target)
            assert resolved.is_file(), (path, target)


def chart_points(prices):
    card = yaml.safe_load((SKILLS / "enerprice-apexcharts/assets/all-in-price.yaml").read_text())
    assert card["type"] == "custom:apexcharts-card"
    series = card["series"][0]
    assert series["unit"] == "ct/kWh"
    script = """
      const fs = require('node:fs');
      const {generator, attributes} = JSON.parse(fs.readFileSync(0, 'utf8'));
      process.stdout.write(JSON.stringify(new Function('entity', generator)({attributes})));
    """
    result = subprocess.run(
        ["node", "-e", script], input=json.dumps({"generator": series["data_generator"], "attributes": prices}),
        text=True, capture_output=True, check=True,
    )
    return json.loads(result.stdout)


def test_chart_keeps_zero_negative_and_offset_times_without_double_vat():
    # The repeated local DST hour must remain two different absolute instants.
    points = chart_points({"all_in_prices": [
        {"time": "2026-10-25T02:00:00+01:00", "price": -0.02},
        {"time": "2026-10-25T02:00:00+02:00", "price": 0},
        {"time": "2026-10-25T03:00:00+01:00", "price": 0.25},
    ]})
    assert [point[1] for point in points] == [0, -2, 25]
    assert points[1][0] - points[0][0] == 3_600_000
    assert len(points) == 3  # No fabricated tomorrow intervals.


@pytest.mark.parametrize("attributes", [{}, {"all_in_prices": None}, {"all_in_prices": {}}, {"all_in_prices": []}])
def test_chart_missing_series_stays_empty(attributes):
    assert chart_points(attributes) == []


def test_chart_does_not_render_bad_values_as_zero():
    assert chart_points({"all_in_prices": [None, {},
        {"time": "not a date", "price": 0.25},
        {"time": "2026-12-08T00:00:00+01:00", "price": None},
        {"time": "2026-12-08T01:00:00+01:00", "price": "unavailable"},
        {"time": "2026-12-08T02:00:00+01:00", "price": "0.25"},
    ]}) == []
