"""
Scans @pytest.mark.req(...) decorators across backend/portal/tests_suite/
and appends/updates the automated pytest requirement-coverage summary inside docs/TRACEABILITY.md.
"""
import ast
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[2]
SUITE_DIR = ROOT / "backend" / "portal" / "tests_suite"
TRACE_FILE = ROOT / "docs" / "TRACEABILITY.md"

START_MARKER = "<!-- AUTO-GENERATED PYTEST REQUIREMENT COVERAGE START -->"
END_MARKER = "<!-- AUTO-GENERATED PYTEST REQUIREMENT COVERAGE END -->"


def extract_req_tags():
    req_to_tests = defaultdict(list)
    for py_file in sorted(SUITE_DIR.glob("test_*.py")):
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                for dec in node.decorator_list:
                    if isinstance(dec, ast.Call):
                        func = dec.func
                        if isinstance(func, ast.Attribute) and func.attr == "req":
                            for arg in dec.args:
                                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                                    req_to_tests[arg.value].append(f"`{py_file.name}::{node.name}`")
    return dict(sorted(req_to_tests.items()))


def update_traceability_doc():
    mapping = extract_req_tags()
    lines = [
        START_MARKER,
        "",
        "## Automated Pytest Requirement Coverage Report (`@pytest.mark.req`)",
        "",
        f"Auto-generated from `backend/portal/tests_suite/` — **{len(mapping)} distinct requirement & QA IDs** tagged directly in pytest.",
        "",
        "| Requirement / QA ID | Linked Pytest Test(s) |",
        "|---|---|",
    ]
    for req_id, tests in mapping.items():
        lines.append(f"| **{req_id}** | {', '.join(sorted(set(tests)))} |")
    lines.extend(["", END_MARKER])
    block = "\n".join(lines)

    existing = TRACE_FILE.read_text(encoding="utf-8") if TRACE_FILE.exists() else ""
    if START_MARKER in existing and END_MARKER in existing:
        before = existing.split(START_MARKER)[0].rstrip()
        after = existing.split(END_MARKER)[1].lstrip()
        updated = f"{before}\n\n{block}\n{after}".rstrip() + "\n"
    else:
        updated = f"{existing.rstrip()}\n\n---\n\n{block}\n"

    TRACE_FILE.write_text(updated, encoding="utf-8")
    print(f"Updated {TRACE_FILE} with {len(mapping)} tagged requirement/QA IDs.")


if __name__ == "__main__":
    update_traceability_doc()
