"""Extract Prometheus alert rules from Helm-rendered Kubernetes manifests."""

import argparse
from pathlib import Path

import yaml


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    with args.manifest.open(encoding="utf-8") as source:
        documents = yaml.safe_load_all(source)

        for document in documents:
            if not isinstance(document, dict):
                continue

            if document.get("kind") != "ConfigMap":
                continue

            if (
                document.get("metadata", {}).get("name")
                != "sentinel-prometheus-server"
            ):
                continue

            rules = document.get("data", {}).get("alerting_rules.yml")
            if not rules or not rules.strip():
                raise SystemExit("Prometheus alert rules are empty.")

            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(rules, encoding="utf-8")
            print(f"Extracted Prometheus alert rules to {args.output}")
            return

    raise SystemExit("Prometheus server ConfigMap not found.")


if __name__ == "__main__":
    main()
