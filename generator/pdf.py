"""Minimal markdown-to-PDF renderer (headings, paragraphs, bullets, pipe tables)."""
from __future__ import annotations

import re
from pathlib import Path

from fpdf import FPDF
from fpdf.fonts import FontFace

NAVY = (20, 45, 80)


_ASCII = {"\u2014": "-", "\u2013": "-", "\u2212": "-", "\u2192": "->", "\u2190": "<-",
          "\u2265": ">=", "\u2264": "<=", "\u00b7": "-", "\u2022": "-", "\u2018": "'",
          "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2026": "...", "\u00a0": " ",
          "\u2248": "~", "\u00d7": "x", "\u2713": "OK", "\u2705": "OK", "\u26a0": "!"}


def _latin1(s: str) -> str:
    """Core PDF fonts only cover Latin-1. Map common symbols, drop the rest (e.g. emoji)."""
    for a, b in _ASCII.items():
        s = s.replace(a, b)
    return s.encode("latin-1", errors="ignore").decode("latin-1")


def _clean(s: str) -> str:
    s = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
    s = re.sub(r"`([^`]*)`", r"\1", s)
    return _latin1(s).strip()


def md_to_pdf(md: str, out_path: Path, header: str = "") -> None:
    pdf = FPDF(format="Letter")
    pdf.set_auto_page_break(True, margin=15)
    pdf.set_margins(18, 16, 18)
    pdf.add_page()
    if header:
        pdf.set_font("Helvetica", "B", 8)
        pdf.set_text_color(*NAVY)
        pdf.cell(0, 5, _latin1(header), new_x="LMARGIN", new_y="NEXT")
        pdf.set_draw_color(*NAVY)
        pdf.line(18, pdf.get_y(), pdf.w - 18, pdf.get_y())
        pdf.ln(3)
    pdf.set_text_color(0, 0, 0)

    lines = md.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [_clean(c) for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r"-+", c.replace(":", "")) for c in cells):
                    rows.append(cells)
                i += 1
            pdf.set_font("Helvetica", "", 9)
            with pdf.table(headings_style=FontFace(emphasis="BOLD", fill_color=(225, 232, 242)),
                           line_height=5, padding=1.5) as table:
                for r in rows:
                    row = table.row()
                    for c in r:
                        row.cell(c)
            pdf.ln(3)
            continue
        if line.startswith("# "):
            pdf.set_font("Helvetica", "B", 15)
            pdf.set_text_color(*NAVY)
            pdf.multi_cell(0, 7, _clean(line[2:]), new_x="LMARGIN", new_y="NEXT")
            pdf.set_text_color(0, 0, 0)
            pdf.ln(2)
        elif line.startswith("## "):
            pdf.ln(1)
            pdf.set_font("Helvetica", "B", 11.5)
            pdf.set_text_color(*NAVY)
            pdf.multi_cell(0, 6, _clean(line[3:]), new_x="LMARGIN", new_y="NEXT")
            pdf.set_text_color(0, 0, 0)
        elif re.match(r"^(- |\d+\. )", line):
            pdf.set_font("Helvetica", "", 10)
            bullet = "-" if line.startswith("- ") else line.split(" ", 1)[0]
            text = line[2:] if line.startswith("- ") else line.split(" ", 1)[1]
            pdf.set_x(22)
            pdf.multi_cell(0, 5, f"{bullet} {_clean(text)}", new_x="LMARGIN", new_y="NEXT")
        elif line.strip() == "":
            pdf.ln(2)
        else:
            pdf.set_font("Helvetica", "", 10)
            pdf.multi_cell(0, 5, _clean(line), new_x="LMARGIN", new_y="NEXT")
        i += 1
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(out_path))
