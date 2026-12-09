#!/usr/bin/env python3
"""Renders `toolbox/tools.template.yaml` into a ready-to-run MCP Toolbox config
while preserving `${ALLOYDB_PASSWORD}` as a runtime environment variable
(so database secrets are NEVER written to disk).
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_dotenv() -> None:
    """Loads repo-root .env into os.environ without overwriting explicit exports."""
    env_path = ROOT / ".env"
    if not env_path.is_file():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        key, val = line.split("=", 1)
        key, val = key.strip(), val.strip()
        if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
            val = val[1:-1]
        if key:
            os.environ.setdefault(key, val)


def render_tools_yaml(template_path: Path, output_path: Path) -> None:
    project_id = os.environ.get("PROJECT_ID") or os.environ.get("GOOGLE_CLOUD_PROJECT") or ""
    if not project_id or project_id == "your-gcp-project-id":
        sys.exit("Error: set PROJECT_ID in .env or environment before rendering tools.yaml.")

    subs = {
        "{{PROJECT_ID}}": project_id,
        "{{REGION}}": os.environ.get("REGION", "us-central1"),
        "{{BQ_LOCATION}}": os.environ.get("BQ_LOCATION", "US"),
        "{{BQ_DATASET}}": os.environ.get("BQ_DATASET", "auraretail_ds"),
        "{{LAKEHOUSE_CATALOG_ID}}": os.environ.get("LAKEHOUSE_CATALOG_ID", "auraretail_lakehouse"),
        "{{ICEBERG_NAMESPACE}}": os.environ.get("ICEBERG_NAMESPACE", "fulfillment"),
        "{{ALLOYDB_CLUSTER_ID}}": os.environ.get("ALLOYDB_CLUSTER_ID", "auraretail-pg18-cluster"),
        "{{ALLOYDB_INSTANCE_ID}}": os.environ.get("ALLOYDB_INSTANCE_ID", "auraretail-pg18-primary"),
        "{{ALLOYDB_DATABASE}}": os.environ.get("ALLOYDB_DATABASE", "postgres"),
        "{{ALLOYDB_USER}}": os.environ.get("ALLOYDB_USER", "postgres"),
    }

    rendered = template_path.read_text(encoding="utf-8")
    for token, value in subs.items():
        rendered = rendered.replace(token, value)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(rendered, encoding="utf-8")
    print(f"[OK] Rendered MCP Toolbox config -> {output_path} (project={project_id})")


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Render MCP Toolbox tools.yaml from tools.template.yaml.")
    parser.add_argument("--template", default=str(ROOT / "toolbox" / "tools.template.yaml"))
    parser.add_argument("--output", default=str(ROOT / "toolbox" / "tools.yaml"))
    args = parser.parse_args()
    render_tools_yaml(Path(args.template), Path(args.output))


if __name__ == "__main__":
    main()
