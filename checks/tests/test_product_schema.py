"""The products schema must refuse an image without its alt text and honesty label.

Slow (two real Astro builds in a temp copy of the project), so it is marked `slow`;
scripts/run_checks.sh runs the whole tests directory, so it always runs there.
"""
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PRODUCT = "src/content/products/carefusion-ai.md"


def _copy_project(tmp_path):
    dst = tmp_path / "site"
    shutil.copytree(
        ROOT, dst,
        ignore=shutil.ignore_patterns("node_modules", "dist", ".astro", ".git", "checks", "__pycache__"),
    )
    os.symlink(ROOT / "node_modules", dst / "node_modules")
    return dst


def _build(site):
    return subprocess.run(
        ["npx", "astro", "build", "--outDir", str(site / "dist")],
        cwd=site, capture_output=True, text=True, timeout=300,
    )


@pytest.mark.slow
def test_image_without_note_fails_build(tmp_path):
    site = _copy_project(tmp_path)
    md = site / PRODUCT
    text = md.read_text(encoding="utf-8")
    assert "\nimage: " in text and "\nimageNote: " in text, "fixture product must carry an image"
    mutated = "".join(l for l in text.splitlines(keepends=True) if not l.startswith("imageNote:"))
    assert mutated != text
    md.write_text(mutated, encoding="utf-8")
    r = _build(site)
    assert r.returncode != 0, "build must fail when imageNote is missing"
    assert "imageAlt and imageNote" in r.stdout + r.stderr


@pytest.mark.slow
def test_unmodified_copy_builds(tmp_path):
    site = _copy_project(tmp_path)
    r = _build(site)
    assert r.returncode == 0, (r.stdout + r.stderr)[-2000:]
