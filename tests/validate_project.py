#!/usr/bin/env python3
"""Zero-dependency automated validation suite for Project 5
(Executive Command Center: Google ADK + MCP Toolbox on Cloud Run).

Checks:
  1. All modules & app compile cleanly via `ast.parse` and `render_tools_yaml.py` works.
  2. `toolbox/tools.template.yaml` parses cleanly as multi-document YAML (v1.19+ format),
     enforces `readOnly: true` + `annotations.readOnlyHint: true` on read-only AlloyDB tools,
     isolates the single gated write tool (`alloydb_trigger_vip_reroute`), and keeps secrets
     parameterized (`${ALLOYDB_PASSWORD}`).
  3. All shell scripts pass `bash -n` syntax checks and bind IAM safely with `--condition=None`.
  4. Dockerfile & `.dockerignore` are present and valid.
  5. All docs, 3 Google-colored diagrams, AGENTS.md, and guided SKILL.md exist and follow
     official Gemini Enterprise Agent Platform naming.
  6. Strict zero-secret / zero-PII scan across tracked repository files.
"""

from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FORBIDDEN_PATTERNS = [
    (r"AIza[0-9A-Za-z\-_]{35}", "Google API key pattern detected"),
    (r"-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----", "Private key block detected"),
    (r"ghp_[A-Za-z0-9]{36}", "GitHub personal access token detected"),
    (r"ya29\.[0-9A-Za-z\-_]+", "OAuth access token detected"),
    (r"\b[a-zA-Z0-9._%+-]+@google\.com\b", "Corporate email leaked"),
]


def check_source_files() -> None:
    py_files = [
        ROOT / "app" / "command_center.py",
        ROOT / "auraretail_agent" / "__init__.py",
        ROOT / "auraretail_agent" / "agent.py",
        ROOT / "auraretail_agent" / "runtime.py",
        ROOT / "toolbox" / "render_tools_yaml.py",
    ]
    for pf in py_files:
        assert pf.is_file(), f"Missing file: {pf}"
        ast.parse(pf.read_text(encoding="utf-8"), filename=str(pf))

    with tempfile.TemporaryDirectory() as tmpdir:
        out_yaml = Path(tmpdir) / "tools.yaml"
        env = dict(os.environ)
        env["PROJECT_ID"] = "demo-validation-proj"
        res = subprocess.run(
            [
                sys.executable,
                str(ROOT / "toolbox" / "render_tools_yaml.py"),
                "--template",
                str(ROOT / "toolbox" / "tools.template.yaml"),
                "--output",
                str(out_yaml),
            ],
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        assert out_yaml.is_file(), f"Renderer did not create {out_yaml}: {res.stderr}"
        rendered = out_yaml.read_text(encoding="utf-8")
        assert "{{" not in rendered, "Unresolved {{placeholder}} remained in rendered tools.yaml"
        assert "${ALLOYDB_PASSWORD}" in rendered, "ALLOYDB_PASSWORD must stay an env var reference"

    print(f"[PASS] App & agent modules AST + tools.yaml renderer verified ({len(py_files)} files)")


def check_toolbox_yaml() -> None:
    tpl_path = ROOT / "toolbox" / "tools.template.yaml"
    assert tpl_path.is_file(), "Missing toolbox/tools.template.yaml"
    raw = tpl_path.read_text(encoding="utf-8")

    try:
        import yaml  # type: ignore

        docs = [d for d in yaml.safe_load_all(raw) if d is not None]
        sources = {d["name"]: d for d in docs if d.get("kind") == "source"}
        tools = {d["name"]: d for d in docs if d.get("kind") == "tool"}
        toolsets = {d["name"]: d for d in docs if d.get("kind") == "toolset"}

        assert {"knowledge-catalog-source", "bigquery-lakehouse-source", "alloydb-readonly-source", "alloydb-action-source"} <= set(sources)
        assert sources["alloydb-readonly-source"].get("readOnly") is True, "alloydb-readonly-source must set readOnly: true"
        assert sources["alloydb-readonly-source"].get("ipType") == "public"
        assert sources["alloydb-action-source"].get("readOnly") is False

        for tname, tdoc in tools.items():
            if tdoc.get("source") == "alloydb-readonly-source":
                ann = tdoc.get("annotations") or {}
                assert ann.get("readOnlyHint") is True, f"{tname} on readOnly source missing annotations.readOnlyHint: true"

        action_tools = [n for n, d in tools.items() if d.get("source") == "alloydb-action-source"]
        assert action_tools == ["alloydb_trigger_vip_reroute"], f"Unexpected write tools: {action_tools}"

        for ts_name, ts_doc in toolsets.items():
            for ref in ts_doc.get("tools", []):
                assert ref in tools, f"Toolset {ts_name} references unknown tool {ref}"

        print(
            f"[PASS] MCP Toolbox YAML verified ({len(sources)} sources, {len(tools)} tools, "
            f"{len(toolsets)} least-privilege toolsets)"
        )
    except ImportError:
        for token in [
            "kind: source",
            "type: dataplex",
            "type: bigquery",
            "type: alloydb-postgres",
            "readOnly: true",
            "readOnlyHint: true",
            "alloydb_trigger_vip_reroute",
        ]:
            assert token in raw, f"Missing expected MCP Toolbox token: {token}"
        print("[PASS] MCP Toolbox YAML structural checks passed")


def check_shell_and_docker() -> None:
    sh_files = [
        ROOT / "entrypoint.sh",
        *sorted((ROOT / "infra").glob("*.sh")),
    ]
    assert len(sh_files) == 5, f"Expected 5 shell scripts (entrypoint + 4 infra), found {len(sh_files)}"
    for sf in sh_files:
        subprocess.run(["bash", "-n", str(sf)], check=True)
        txt = sf.read_text(encoding="utf-8")
        if "add-iam-policy-binding" in txt:
            assert "--condition=None" in txt, f"{sf.name}: IAM binding missing --condition=None"

    deploy_sh = (ROOT / "infra" / "03_deploy_cloud_run.sh").read_text(encoding="utf-8")
    assert "--set-secrets=" in deploy_sh, "Cloud Run deploy must inject ALLOYDB_PASSWORD via Secret Manager"
    assert "roles/alloydb.client" in deploy_sh
    assert "roles/aiplatform.user" in deploy_sh

    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "mcp-toolbox-for-databases" in dockerfile
    assert "ENTRYPOINT" in dockerfile
    assert (ROOT / ".dockerignore").is_file()

    print(f"[PASS] Shell scripts ({len(sh_files)}, bash -n clean, --condition=None safe) & Dockerfile verified")


def check_docs_and_branding() -> None:
    required = [
        "README.md",
        "AGENTS.md",
        "LICENSE",
        ".gitignore",
        ".dockerignore",
        ".env.example",
        "requirements.txt",
        "docs/BLOG_POST.md",
        "docs/IMPLEMENTATION_GUIDE.md",
        "docs/images/part5_command_center_arch.jpg",
        "docs/images/part5_multi_agent_mcp_flow.jpg",
        "docs/images/part5_closed_loop_aha_flow.jpg",
        ".agents/skills/auraretail-adk-mcp-lab/SKILL.md",
        ".agents/skills/auraretail-adk-mcp-lab/references/troubleshooting.md",
    ]
    for rel in required:
        p = ROOT / rel
        assert p.is_file() and p.stat().st_size > 0, f"Missing or empty asset: {rel}"

    for doc_rel in ("README.md", "docs/BLOG_POST.md", "docs/IMPLEMENTATION_GUIDE.md", ".agents/skills/auraretail-adk-mcp-lab/SKILL.md"):
        doc_txt = (ROOT / doc_rel).read_text(encoding="utf-8")
        assert "Gemini Enterprise Agent Platform" in doc_txt, f"{doc_rel} must reference Gemini Enterprise Agent Platform"
        assert "Vertex AI" not in doc_txt, f"{doc_rel} still contains retired 'Vertex AI' brand text!"
        assert "Looker" not in doc_txt, f"{doc_rel} should not mention Looker!"

    skill_txt = (ROOT / ".agents/skills/auraretail-adk-mcp-lab/SKILL.md").read_text(encoding="utf-8")
    assert "name: auraretail-adk-mcp-lab" in skill_txt
    assert "gcp-adk-mcp-data-agent" in skill_txt
    print(f"[PASS] All {len(required)} docs, Google-colored diagrams, branding & Antigravity Lab Skill verified")


def check_zero_secrets() -> None:
    self_path = Path(__file__).resolve()
    scanned = 0
    for fpath in sorted(ROOT.rglob("*")):
        if (
            not fpath.is_file()
            or fpath.resolve() == self_path
            or ".git" in fpath.parts
            or "__pycache__" in fpath.parts
            or fpath.suffix.lower() in {".jpg", ".jpeg", ".png"}
            or fpath.name in {".env", "toolbox", "tools.yaml"}
        ):
            continue
        scanned += 1
        text = fpath.read_text(encoding="utf-8", errors="ignore")
        for pat, msg in FORBIDDEN_PATTERNS:
            if re.search(pat, text):
                raise AssertionError(f"{fpath.relative_to(ROOT)}: {msg}")
    print(f"[PASS] Zero-secret & zero-PII scan passed across {scanned} files")


def main() -> None:
    check_source_files()
    check_toolbox_yaml()
    check_shell_and_docker()
    check_docs_and_branding()
    check_zero_secrets()
    print("\nALL PROJECT 5 VALIDATION CHECKS PASSED!")


if __name__ == "__main__":
    main()
