"""Kopier-Test: `vfh_core.py` ist bis auf den Modulkopf eine Kopie von `axu_core.py` aus algorithmus-x-demo. Übersprungen,
wenn die Quelle nicht neben diesem Repo liegt (z. B. in der CI)."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT.parent / "algorithmus-x-demo" / "axu_core.py"


def body(path: Path) -> str:
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    assert text.startswith('"""')
    return text[text.index('"""', 3) + 3:]


def test_core_names_its_origin():
    assert "algorithmus-x-demo" in (ROOT / "vfh_core.py").read_text(encoding="utf-8")


@pytest.mark.skipif(not SOURCE.exists(), reason="Quelle algorithmus-x-demo liegt nicht neben dem Repo")
def test_copy_matches_the_source_if_present():
    assert body(ROOT / "vfh_core.py") == body(SOURCE)
