
"""Tests for reproducible Grafana dashboard provisioning."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/render_grafana_values.py"
DASHBOARD = ROOT / "infrastructure/monitoring/dashboards/sentinel-overview.json"


def test_dashboard_definition():
    dashboard = json.loads(DASHBOARD.read_text(encoding="utf-8"))

    assert dashboard["uid"] == "sentinel-overview"
    assert dashboard["title"] == "Sentinel | Service Overview"
    assert len(dashboard["panels"]) == 4

    panel_titles = {panel["title"] for panel in dashboard["panels"]}

    assert panel_titles == {
        "Scrape Health",
        "HTTP Requests / Second",
        "HTTP 5xx Errors / Second",
        "P95 Request Latency",
    }


def test_grafana_values_generation(tmp_path):
    output = tmp_path / "grafana-values.yaml"

    result = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--output",
            str(output),
        ],
        capture_output=True,
        text=True,
        check=True,
    )

    rendered = output.read_text(encoding="utf-8")

    assert "Generated Grafana values:" in result.stdout
    assert "json: |" in rendered
    assert '"uid": "sentinel-overview"' in rendered
    assert '"title": "Sentinel | Service Overview"' in rendered
    assert "file: dashboards/sentinel-overview.json" not in rendered



def test_dashboard_json_has_valid_queries():
    dashboard = json.loads(DASHBOARD.read_text(encoding="utf-8"))

    for panel in dashboard["panels"]:
        assert panel["datasource"]["uid"] == "sentinel-prometheus"
        assert panel["targets"], f"Missing query: {panel['title']}"

        for target in panel["targets"]:
            assert target["expr"].strip()
