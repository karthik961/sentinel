
#!/usr/bin/env python3
"""Embed Sentinel's dashboard JSON into Grafana Helm values."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

VALUES = ROOT / "infrastructure/monitoring/grafana-values.yaml"
DASHBOARD = ROOT / "infrastructure/monitoring/dashboards/sentinel-overview.json"

PLACEHOLDER = """    sentinel-overview:
      file: dashboards/sentinel-overview.json"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Path for generated Helm values",
    )
    args = parser.parse_args()

    dashboard_text = DASHBOARD.read_text(encoding="utf-8")
    dashboard = json.loads(dashboard_text)

    if dashboard.get("uid") != "sentinel-overview":
        raise ValueError("Unexpected dashboard UID")

    if len(dashboard.get("panels", [])) != 4:
        raise ValueError("Expected four dashboard panels")

    values = VALUES.read_text(encoding="utf-8")

    if values.count(PLACEHOLDER) != 1:
        raise ValueError("Expected exactly one dashboard placeholder")

    embedded_json = "\n".join(
        "        " + line
        for line in dashboard_text.splitlines()
    )

    replacement = (
        "    sentinel-overview:\n"
        "      json: |\n"
        + embedded_json
    )

    rendered = values.replace(PLACEHOLDER, replacement)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(rendered + "\n", encoding="utf-8")

    print(f"Generated Grafana values: {args.output}")


if __name__ == "__main__":
    main()
