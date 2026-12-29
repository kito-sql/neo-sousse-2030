"""Compile le rapport et le guide : uv run --with typst python rapport/source/build.py"""

from pathlib import Path

import typst

RAPPORT = Path(__file__).resolve().parents[1]
for source, pdf in (("rapport.typ", "Rapport_Neo-Sousse_2030.pdf"),
                    ("guide_en.typ", "Presentation_Guide_EN.pdf")):
    out = RAPPORT / pdf
    data, warns = typst.compile_with_warnings(RAPPORT / "source" / source, root=RAPPORT)
    out.write_bytes(data)
    print(f"{pdf}: {len(data):,} bytes, {len(warns)} warnings")
    for w in warns:
        print(f"  WARN: {getattr(w, 'message', w)}")
