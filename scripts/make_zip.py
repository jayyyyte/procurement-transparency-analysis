"""Build the submission zip without touching the working folder.

Only the paths in INCLUDE are packed, so drafts, slides, the written report, videos, logs and
raw/interim/processed data stay out unless they are listed here.

Usage: python scripts/make_zip.py  ->  dist/procurement-transparency-analysis.zip
"""
from __future__ import annotations

import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INCLUDE = [
    "readme.txt", "README.md", "requirements.txt", "pytest.ini", "run_pipeline.py",
    "Dockerfile", ".dockerignore", "render.yaml", "requirements-ui.txt",
    "config", "src", "scripts", "tests", "data/sample",
    "docs/requirements.md", "docs/requirements_specification.docx", "docs/diagram_system_design",
    "reports/phase0", "reports/phase0_feasibility.md", "reports/data_quality.md",
    "reports/eda_insights.md", "reports/statistical_inference.md", "reports/report_assets.md",
    "reports/figures", "reports/tables",
]
EXCLUDE_PARTS = {"__pycache__", ".pytest_cache"}

# Internal docs are not packed, so references to them are dropped from the packed copies only.
REPLACE = {
    "README.md": [(", [`docs/team-plan.md`](docs/team-plan.md)", ""), ("Đặc tả & phân vai", "Đặc tả")],
    "readme.txt": [(", render_diagram.py", ""), ("requirements.md, team-plan.md", "requirements.md")],
    "docs/requirements.md": [("[Nhật ký mục 3.4](work-log.md)", "Nhật ký làm việc của nhóm"),
                             ("[nhật ký mục 3.1–3.3](work-log.md)", "nhật ký làm việc của nhóm")],
}


def packed_bytes(rel: str, path: Path) -> bytes:
    data = path.read_bytes()
    for old, new in REPLACE.get(rel, []):
        if old.encode() not in data:
            raise SystemExit(f"{rel}: text to replace not found: {old!r}. Update REPLACE.")
        data = data.replace(old.encode(), new.encode())
    return data


def main() -> None:
    missing = [item for item in INCLUDE if not (ROOT / item).exists()]
    if missing:
        raise SystemExit(f"Missing: {', '.join(missing)}")
    out = ROOT / "dist" / "procurement-transparency-analysis.zip"
    out.parent.mkdir(exist_ok=True)
    n = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for item in INCLUDE:
            p = ROOT / item
            files = [p] if p.is_file() else sorted(x for x in p.rglob("*") if x.is_file())
            for f in files:
                rel = f.relative_to(ROOT)
                if EXCLUDE_PARTS & set(rel.parts) or f.suffix == ".pyc" or f.name.startswith("~$"):
                    continue
                z.writestr(f"procurement-transparency-analysis/{rel.as_posix()}",
                           packed_bytes(rel.as_posix(), f))
                n += 1
    print(f"{out} ({n} files, {out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
