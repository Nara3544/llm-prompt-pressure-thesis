"""Markdown (thesis_v3 chapters) -> .docx with real heading styles, tables, bold/italic/code runs, simple TeX to text."""
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

TEX = {r"\alpha": "α", r"\beta": "β", r"\varepsilon": "ε", r"\lambda": "λ", r"\rho": "ρ", r"\sum": "Σ", r"\times": "×",
       r"\neq": "≠", r"\dots": "…", r"\approx": "≈", r"\sqrt": "√", r"\cdot": "·", r"\leq": "≤", r"\geq": "≥", r"\pm": "±",
       r"\log": "log", r"\mathbf": "", r"\max": "max", r"\min": "min", r"\mid": "|", r"\quad": " ", r"\,": " ", r"\;": " ", r"\%": "%"}


def tex(s):
    s = re.sub(r"\\text\{([^}]*)\}", r"\1", s)
    s = re.sub(r"\\mathrm\{([^}]*)\}", r"\1", s)
    s = re.sub(r"\\frac\{([^}]*)\}\{([^}]*)\}", r"(\1)/(\2)", s)
    for k in sorted(TEX, key=len, reverse=True):
        s = s.replace(k, TEX[k])
    s = re.sub(r"_\{([^}]*)\}", r"_\1", s)
    s = re.sub(r"\^\{([^}]*)\}", r"^\1", s)
    s = s.replace("{", "").replace("}", "")
    return s


def runs(par, text, italic_all=False, size=None):
    text = re.sub(r"\$\$(.+?)\$\$", lambda m: tex(m.group(1)), text)
    text = re.sub(r"\$([^$]+)\$", lambda m: tex(m.group(1)), text)
    text = text.replace("<br>", "\n")
    for tok in re.split(r"(\*\*[^*]+\*\*|`[^`]+`|(?<![*\w])\*[^*\n]+\*(?!\*))", text):
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**"):
            r = par.add_run(tok[2:-2]); r.bold = True
        elif tok.startswith("`") and tok.endswith("`"):
            r = par.add_run(tok[1:-1]); r.font.name = "Consolas"
        elif tok.startswith("*") and tok.endswith("*") and len(tok) > 2:
            r = par.add_run(tok[1:-1]); r.italic = True
        else:
            r = par.add_run(tok)
        if italic_all:
            r.italic = True
        if size:
            r.font.size = Pt(size)


def build(files, out, title, subtitle_lines=(), img_base=None):
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Yu Mincho"
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Yu Mincho")
    st.font.size = Pt(10.5)
    t = doc.add_paragraph(style="Title")
    runs(t, title)
    for line in subtitle_lines:
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; runs(p, line)
    first_h1 = True
    for f in files:
        base = Path(img_base) if img_base else Path(f).parent
        lines = Path(f).read_text(encoding="utf-8").splitlines()
        i = 0
        while i < len(lines):
            s = lines[i].strip()
            if not s or s == "---" or s.startswith("**仮タイトル**") or (s.startswith("<!--") and s.endswith("-->")):
                i += 1; continue
            m = re.match(r"^!\[[^\]]*\]\(([^)]+)\)$", s)
            if m:
                doc.add_picture(str(base / m.group(1)), width=Cm(15.5))
                doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
                i += 1; continue
            m = re.match(r"^(#{1,6})\s+(.*)", s)
            if m:
                if len(m.group(1)) == 1:
                    if not first_h1:
                        doc.add_page_break()
                    first_h1 = False
                h = doc.add_heading(level=min(len(m.group(1)), 4))
                runs(h, m.group(2)); i += 1; continue
            if s.startswith("$$"):
                buf = s
                while not (buf.count("$$") >= 2) and i + 1 < len(lines):
                    i += 1; buf += " " + lines[i].strip()
                p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                runs(p, buf); i += 1; continue
            if s.startswith("|"):
                rows = []
                while i < len(lines) and lines[i].strip().startswith("|"):
                    cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                    if not all(re.fullmatch(r":?-+:?", c) for c in cells if c):
                        rows.append(cells)
                    i += 1
                ncol = max(len(r) for r in rows)
                tb = doc.add_table(rows=len(rows), cols=ncol)
                tb.style = "Table Grid"
                for r_i, r in enumerate(rows):
                    for c_i in range(ncol):
                        cell = tb.cell(r_i, c_i)
                        cell.paragraphs[0].text = ""
                        runs(cell.paragraphs[0], r[c_i] if c_i < len(r) else "", size=9)
                        if r_i == 0:
                            for run in cell.paragraphs[0].runs:
                                run.bold = True
                doc.add_paragraph()
                continue
            if s.startswith(">"):
                buf = []
                while i < len(lines) and lines[i].strip().startswith(">"):
                    buf.append(lines[i].strip()[1:].strip()); i += 1
                p = doc.add_paragraph(); runs(p, " ".join(buf).strip("*"), italic_all=True, size=9)
                continue
            m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)", lines[i])
            if m:
                while i < len(lines):
                    m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)", lines[i])
                    if not m:
                        if lines[i].strip() and lines[i].startswith("   "):
                            runs(doc.paragraphs[-1], " " + lines[i].strip()); i += 1; continue
                        break
                    lvl = 2 if len(m.group(1)) >= 2 else 1
                    sty = ("List Number" if m.group(2)[0].isdigit() else "List Bullet") + (" 2" if lvl == 2 else "")
                    p = doc.add_paragraph(style=sty); runs(p, m.group(3)); i += 1
                continue
            buf = []
            while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\||>|\$\$|[-*]\s|\d+\.\s|!\[|<!--)", lines[i].strip()) and lines[i].strip() != "---":
                buf.append(lines[i].strip()); i += 1
            p = doc.add_paragraph(); runs(p, "".join(buf))
    doc.save(out)


if __name__ == "__main__":
    build(sys.argv[3:], sys.argv[1], sys.argv[2])
