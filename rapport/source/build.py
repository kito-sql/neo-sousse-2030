"""Compile le rapport PDF : uv run --with typst python rapport/source/build.py"""

from pathlib import Path

import typst

RAPPORT = Path(__file__).resolve().parents[1]
typst.compile(RAPPORT / "source" / "rapport.typ", root=RAPPORT,
              output=RAPPORT / "Rapport_Neo-Sousse_2030.pdf")
