"""Convert every page of Naji's grammar to Unicode text + tables (one file per page).

  python scripts/naji/extract_pages.py <pdf> <out_dir>
"""
import json, sys
from pathlib import Path

import pdfplumber

sys.path.insert(0, str(Path(__file__).parent))
from geez1 import BASE, MARKS, PASSTHRU, _with_order  # noqa: E402

LEGACY = "Ge'ez 1 Normal"


def fix_page(page):
    chars = page.objects.get("char", [])
    order = sorted(range(len(chars)), key=lambda i: (round(chars[i]["top"] / 3), chars[i]["x0"]))
    keep, last = {}, None
    for i in order:
        c = dict(chars[i])
        if c["fontname"].split("+", 1)[0] == LEGACY:
            o = ord(c["text"])
            if o in MARKS:
                if last is not None and "ሀ" <= keep[last]["text"] <= "፿" and abs(keep[last]["top"] - c["top"]) < 4:
                    keep[last]["text"] = _with_order(keep[last]["text"], MARKS[o])
                    keep[last]["x1"] = c["x1"]
                continue
            c["text"] = BASE.get(o, c["text"] if o in PASSTHRU else "�")
        keep[i] = c
        last = i
    page._objects["char"] = [keep[i] for i in range(len(chars)) if i in keep]
    return page


def clean(s):
    return (s or "").replace("፡፡", "።").strip()


def main(pdf_path, out_dir):
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    unknown = 0
    with pdfplumber.open(pdf_path) as pdf:
        for n, page in enumerate(pdf.pages, 1):
            fix_page(page)
            text = clean(page.extract_text(y_tolerance=6))
            tables = [[[clean(c).replace("\n", " ") for c in row] for row in t] for t in page.extract_tables()]
            unknown += text.count("�")
            body = f"### PAGE {n}\n{text}\n"
            for ti, t in enumerate(tables, 1):
                body += f"\n--- TABLE {ti}\n" + "\n".join(" | ".join(r) for r in t) + "\n"
            (out / f"page_{n:03d}.txt").write_text(body, encoding="utf-8")
    print("pages:", n, "unknown glyphs:", unknown)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
