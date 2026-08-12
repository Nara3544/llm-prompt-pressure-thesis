from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import Iterable

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "docs" / "commentary_paper_three_gates.md"
DEFAULT_OUTPUT = ROOT / "outputs" / "commentary_paper" / "LLM_dialogue_marker_commentary_ja.docx"

BODY_FONT = "Yu Mincho"
HEADING_FONT = "Yu Gothic"
MONO_FONT = "Consolas"
BLUE = "2E74B5"
DARK_BLUE = "203748"
DARKER_BLUE = "1F4D78"
MUTED = "666666"
LIGHT_FILL = "F4F6F9"
TABLE_FILL = "F4F6F9"
TABLE_BORDER = "B8C2CC"
GOLD = "9A6C00"
CONTENT_WIDTH_DXA = 9360
TABLE_INDENT_DXA = 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def set_run_font(
    run,
    *,
    name: str = BODY_FONT,
    size: float | None = None,
    color: str | None = None,
    bold: bool | None = None,
    italic: bool | None = None,
) -> None:
    run.font.name = name
    if run._element.get_or_add_rPr().rFonts is None:
        run._element.get_or_add_rPr().append(OxmlElement("w:rFonts"))
    fonts = run._element.get_or_add_rPr().rFonts
    fonts.set(qn("w:ascii"), name)
    fonts.set(qn("w:hAnsi"), name)
    fonts.set(qn("w:eastAsia"), name)
    if size is not None:
        run.font.size = Pt(size)
    if color is not None:
        run.font.color.rgb = RGBColor.from_string(color)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic


def set_style_font(style, name: str, size: float, color: str = "000000") -> None:
    style.font.name = name
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor.from_string(color)
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.rFonts
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for key in ("ascii", "hAnsi", "eastAsia"):
        rfonts.set(qn(f"w:{key}"), name)


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_margins(cell, top: int = 80, bottom: int = 80, start: int = 120, end: int = 120) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = tc_pr.find(qn("w:tcMar"))
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for edge, value in (("top", top), ("bottom", bottom), ("start", start), ("end", end)):
        node = tc_mar.find(qn(f"w:{edge}"))
        if node is None:
            node = OxmlElement(f"w:{edge}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_table_borders(table) -> None:
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.find(qn("w:tblBorders"))
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        node = borders.find(qn(f"w:{edge}"))
        if node is None:
            node = OxmlElement(f"w:{edge}")
            borders.append(node)
        node.set(qn("w:val"), "single")
        node.set(qn("w:sz"), "4")
        node.set(qn("w:color"), TABLE_BORDER)


def compute_column_widths(rows: list[list[str]]) -> list[int]:
    column_count = len(rows[0])
    max_lengths = []
    for column in range(column_count):
        maximum = max(len(row[column]) for row in rows)
        max_lengths.append(max(4.0, min(42.0, maximum ** 0.5 * 4.0)))
    minimum = 900 if column_count >= 5 else 1100
    remaining = CONTENT_WIDTH_DXA - minimum * column_count
    if remaining < 0:
        minimum = CONTENT_WIDTH_DXA // column_count
        remaining = CONTENT_WIDTH_DXA - minimum * column_count
    weight_total = sum(max_lengths)
    widths = [minimum + int(remaining * weight / weight_total) for weight in max_lengths]
    widths[-1] += CONTENT_WIDTH_DXA - sum(widths)
    return widths


def apply_table_geometry(table, widths: list[int]) -> None:
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    tbl_pr = table._tbl.tblPr
    layout = tbl_pr.find(qn("w:tblLayout"))
    if layout is None:
        layout = OxmlElement("w:tblLayout")
        tbl_pr.append(layout)
    layout.set(qn("w:type"), "fixed")
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:w"), str(CONTENT_WIDTH_DXA))
    tbl_w.set(qn("w:type"), "dxa")
    tbl_ind = tbl_pr.find(qn("w:tblInd"))
    if tbl_ind is None:
        tbl_ind = OxmlElement("w:tblInd")
        tbl_pr.append(tbl_ind)
    tbl_ind.set(qn("w:w"), str(TABLE_INDENT_DXA))
    tbl_ind.set(qn("w:type"), "dxa")

    grid = table._tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for width in widths:
        col = OxmlElement("w:gridCol")
        col.set(qn("w:w"), str(width))
        grid.append(col)
    for row in table.rows:
        for cell, width in zip(row.cells, widths, strict=True):
            tc_pr = cell._tc.get_or_add_tcPr()
            tc_w = tc_pr.find(qn("w:tcW"))
            if tc_w is None:
                tc_w = OxmlElement("w:tcW")
                tc_pr.append(tc_w)
            tc_w.set(qn("w:w"), str(width))
            tc_w.set(qn("w:type"), "dxa")
            cell.width = Inches(width / 1440)


def mark_header_row(row) -> None:
    tr_pr = row._tr.get_or_add_trPr()
    header = tr_pr.find(qn("w:tblHeader"))
    if header is None:
        header = OxmlElement("w:tblHeader")
        tr_pr.append(header)
    header.set(qn("w:val"), "true")


def paragraph_shading(paragraph, fill: str) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    shd = p_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        p_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def paragraph_left_border(paragraph, color: str = BLUE, size: int = 18, space: int = 8) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    p_bdr = p_pr.find(qn("w:pBdr"))
    if p_bdr is None:
        p_bdr = OxmlElement("w:pBdr")
        p_pr.append(p_bdr)
    left = p_bdr.find(qn("w:left"))
    if left is None:
        left = OxmlElement("w:left")
        p_bdr.append(left)
    left.set(qn("w:val"), "single")
    left.set(qn("w:sz"), str(size))
    left.set(qn("w:space"), str(space))
    left.set(qn("w:color"), color)


def add_page_field(paragraph) -> None:
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for node in (begin, instr, separate, text, end):
        run._r.append(node)
    set_run_font(run, name=HEADING_FONT, size=9, color=MUTED)


def add_hyperlink(paragraph, label: str, url: str) -> None:
    part = paragraph.part
    relationship_id = part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), relationship_id)
    run = OxmlElement("w:r")
    r_pr = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), BLUE)
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    fonts = OxmlElement("w:rFonts")
    for key in ("ascii", "hAnsi", "eastAsia"):
        fonts.set(qn(f"w:{key}"), BODY_FONT)
    r_pr.extend([fonts, color, underline])
    text = OxmlElement("w:t")
    text.text = label
    run.extend([r_pr, text])
    hyperlink.append(run)
    paragraph._p.append(hyperlink)


INLINE_PATTERN = re.compile(
    r"(\[([^\]]+)\]\((https?://[^)]+)\)|\*\*([^*]+)\*\*|`([^`]+)`|_([^_]+)_|\*([^*]+)\*)"
)


def add_inline(paragraph, text: str, *, default_size: float = 11.0) -> None:
    cursor = 0
    for match in INLINE_PATTERN.finditer(text):
        if match.start() > cursor:
            run = paragraph.add_run(text[cursor : match.start()])
            set_run_font(run, size=default_size)
        if match.group(2) is not None:
            add_hyperlink(paragraph, match.group(2), match.group(3))
        elif match.group(4) is not None:
            run = paragraph.add_run(match.group(4))
            set_run_font(run, size=default_size, bold=True)
        elif match.group(5) is not None:
            run = paragraph.add_run(match.group(5))
            set_run_font(run, name=MONO_FONT, size=max(8.5, default_size - 0.5), color=DARKER_BLUE)
        else:
            content = match.group(6) if match.group(6) is not None else match.group(7)
            run = paragraph.add_run(content)
            set_run_font(run, size=default_size, italic=True)
        cursor = match.end()
    if cursor < len(text):
        run = paragraph.add_run(text[cursor:])
        set_run_font(run, size=default_size)


def parse_front_matter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end < 0:
        raise ValueError("Unclosed front matter")
    metadata: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            metadata[key.strip()] = value.strip().strip('"')
    return metadata, text[end + 5 :]


def configure_section_geometry(section) -> None:
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.header_distance = Inches(0.492)
    section.footer_distance = Inches(0.492)


def add_running_header_footer(section) -> None:
    section.header.is_linked_to_previous = False
    section.footer.is_linked_to_previous = False
    section.different_first_page_header_footer = False

    header = section.header
    p = header.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run("LLM dialogue-marker commentary")
    set_run_font(run, name=HEADING_FONT, size=8.5, color=MUTED)

    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    add_page_field(p)


def restart_page_numbering(section, start: int = 1) -> None:
    sect_pr = section._sectPr
    page_number_type = sect_pr.find(qn("w:pgNumType"))
    if page_number_type is None:
        page_number_type = OxmlElement("w:pgNumType")
        sect_pr.append(page_number_type)
    page_number_type.set(qn("w:start"), str(start))


def configure_document(doc: Document) -> None:
    cover_section = doc.sections[0]
    configure_section_geometry(cover_section)
    cover_section.different_first_page_header_footer = False

    normal = doc.styles["Normal"]
    set_style_font(normal, BODY_FONT, 11, "000000")
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(8)
    normal.paragraph_format.line_spacing = 1.333
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    heading_tokens = {
        "Heading 1": (16, BLUE, 18, 10),
        "Heading 2": (13, BLUE, 12, 6),
        "Heading 3": (12, DARKER_BLUE, 8, 4),
    }
    for name, (size, color, before, after) in heading_tokens.items():
        style = doc.styles[name]
        set_style_font(style, HEADING_FONT, size, color)
        style.font.bold = True
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.keep_together = True

    caption = doc.styles["Caption"]
    set_style_font(caption, BODY_FONT, 9, MUTED)
    caption.font.italic = False
    caption.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.paragraph_format.space_before = Pt(4)
    caption.paragraph_format.space_after = Pt(8)
    caption.paragraph_format.line_spacing = 1.15

def add_cover(doc: Document, metadata: dict[str, str]) -> None:
    for _ in range(5):
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(10)
    kicker = doc.add_paragraph()
    kicker.alignment = WD_ALIGN_PARAGRAPH.CENTER
    kicker.paragraph_format.space_after = Pt(16)
    run = kicker.add_run(metadata.get("document_type", "COMMENTARY / EMPIRICAL REANALYSIS"))
    set_run_font(run, name=HEADING_FONT, size=10.5, color=GOLD, bold=True)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.space_after = Pt(12)
    title.paragraph_format.keep_with_next = True
    run = title.add_run(metadata.get("title", "Commentary"))
    set_run_font(run, name=HEADING_FONT, size=26, color=DARK_BLUE, bold=True)

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.paragraph_format.space_after = Pt(36)
    run = subtitle.add_run(metadata.get("subtitle", ""))
    set_run_font(run, name=HEADING_FONT, size=14, color=DARKER_BLUE)

    date = doc.add_paragraph()
    date.alignment = WD_ALIGN_PARAGRAPH.CENTER
    date.paragraph_format.space_after = Pt(5)
    run = date.add_run(metadata.get("date", "2026-07-28"))
    set_run_font(run, name=HEADING_FONT, size=10.5, color=MUTED, bold=True)

    note = doc.add_paragraph()
    note.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = note.add_run(metadata.get("note", "Graduation-thesis commentary draft"))
    set_run_font(run, name=BODY_FONT, size=9.5, color=MUTED, italic=True)
    body_section = doc.add_section(WD_SECTION.NEW_PAGE)
    configure_section_geometry(body_section)
    add_running_header_footer(body_section)
    restart_page_numbering(body_section, 1)


def split_table_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def is_separator_row(line: str) -> bool:
    cells = split_table_row(line)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells)


def add_table(doc: Document, rows: list[list[str]]) -> None:
    table = doc.add_table(rows=len(rows), cols=len(rows[0]))
    table.alignment = WD_TABLE_ALIGNMENT.LEFT
    widths = compute_column_widths(rows)
    for row_index, values in enumerate(rows):
        for column_index, value in enumerate(values):
            cell = table.cell(row_index, column_index)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_margins(cell)
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_before = Pt(0)
            paragraph.paragraph_format.space_after = Pt(2)
            paragraph.paragraph_format.line_spacing = 1.15
            if row_index == 0:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                set_cell_shading(cell, TABLE_FILL)
            else:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT if column_index < 2 else WD_ALIGN_PARAGRAPH.CENTER
            add_inline(paragraph, value, default_size=9.0)
            for run in paragraph.runs:
                if row_index == 0:
                    run.bold = True
                    set_run_font(run, name=HEADING_FONT, size=9, color=DARK_BLUE, bold=True)
    mark_header_row(table.rows[0])
    apply_table_geometry(table, widths)
    set_table_borders(table)
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(0)
    spacer.paragraph_format.space_after = Pt(4)


def set_image_alt_text(inline_shape, alt_text: str) -> None:
    doc_pr = inline_shape._inline.docPr
    doc_pr.set("descr", alt_text)
    doc_pr.set("title", alt_text)


def add_image(doc: Document, source: Path, alt_text: str) -> None:
    if not source.exists():
        raise FileNotFoundError(source)
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(6)
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.paragraph_format.keep_with_next = True
    run = paragraph.add_run()
    shape = run.add_picture(str(source), width=Inches(6.15))
    set_image_alt_text(shape, alt_text)


def add_source_note(doc: Document, text: str) -> None:
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(4)
    paragraph.paragraph_format.space_after = Pt(4)
    paragraph.paragraph_format.line_spacing = 1.15
    add_inline(paragraph, text, default_size=9)
    for run in paragraph.runs:
        run.font.color.rgb = RGBColor.from_string(MUTED)


def build_from_markdown(doc: Document, markdown_path: Path, body: str) -> None:
    lines = body.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index].rstrip()
        if not line.strip():
            index += 1
            continue
        if line.startswith("#### "):
            doc.add_paragraph(line[5:].strip(), style="Heading 3")
            index += 1
            continue
        if line.startswith("### "):
            doc.add_paragraph(line[4:].strip(), style="Heading 2")
            index += 1
            continue
        if line.startswith("## "):
            doc.add_paragraph(line[3:].strip(), style="Heading 1")
            index += 1
            continue
        if line.startswith("# "):
            doc.add_paragraph(line[2:].strip(), style="Heading 1")
            index += 1
            continue
        image_match = re.fullmatch(r"!\[([^]]*)\]\(([^)]+)\)", line.strip())
        if image_match:
            image_path = (markdown_path.parent / image_match.group(2)).resolve()
            add_image(doc, image_path, image_match.group(1))
            index += 1
            continue
        if line.startswith("|") and index + 1 < len(lines) and is_separator_row(lines[index + 1]):
            rows = [split_table_row(line)]
            index += 2
            while index < len(lines) and lines[index].strip().startswith("|"):
                rows.append(split_table_row(lines[index]))
                index += 1
            if any(len(row) != len(rows[0]) for row in rows):
                raise ValueError(f"Inconsistent table near line {index}")
            add_table(doc, rows)
            continue
        if line.startswith("> "):
            chunks = [line[2:].strip()]
            index += 1
            while index < len(lines) and lines[index].startswith("> "):
                chunks.append(lines[index][2:].strip())
                index += 1
            paragraph = doc.add_paragraph()
            paragraph.paragraph_format.left_indent = Inches(0.18)
            paragraph.paragraph_format.right_indent = Inches(0.12)
            paragraph.paragraph_format.space_before = Pt(6)
            paragraph.paragraph_format.space_after = Pt(10)
            paragraph.paragraph_format.line_spacing = 1.25
            paragraph_shading(paragraph, LIGHT_FILL)
            paragraph_left_border(paragraph)
            add_inline(paragraph, " ".join(chunks), default_size=10.5)
            continue
        list_match = re.match(r"^([-*])\s+(.+)$", line)
        number_match = re.match(r"^(\d+)\.\s+(.+)$", line)
        if list_match or number_match:
            numbered = number_match is not None
            pattern = r"^(\d+)\.\s+(.+)$" if numbered else r"^([-*])\s+(.+)$"
            style = "List Number" if numbered else "List Bullet"
            while index < len(lines):
                item_match = re.match(pattern, lines[index].strip())
                if item_match is None:
                    break
                paragraph = doc.add_paragraph(style=style)
                paragraph.paragraph_format.space_after = Pt(3)
                add_inline(paragraph, item_match.group(2), default_size=11)
                index += 1
            continue
        if line.startswith("_図") and line.endswith("_"):
            paragraph = doc.add_paragraph(style="Caption")
            add_inline(paragraph, line[1:-1], default_size=9)
            index += 1
            continue
        if line.startswith(("出典：", "注：", "再現性注記：")):
            add_source_note(doc, line)
            index += 1
            continue
        if line == "---":
            index += 1
            continue

        paragraph_lines = [line.strip()]
        index += 1
        while index < len(lines):
            candidate = lines[index].rstrip()
            if not candidate.strip():
                break
            if candidate.startswith(("#", "> ", "|", "![")):
                break
            if candidate.startswith("_図") and candidate.endswith("_"):
                break
            paragraph_lines.append(candidate.strip())
            index += 1
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.keep_together = False
        add_inline(paragraph, " ".join(paragraph_lines), default_size=11)


def audit_document(doc: Document) -> None:
    assert len(doc.sections) == 2
    for section in doc.sections:
        assert round(section.page_width.inches, 3) == 8.5
        assert round(section.page_height.inches, 3) == 11.0
        assert all(
            round(value.inches, 3) == 1.0
            for value in (
                section.top_margin,
                section.bottom_margin,
                section.left_margin,
                section.right_margin,
            )
        )
    page_number_type = doc.sections[1]._sectPr.find(qn("w:pgNumType"))
    assert page_number_type is not None
    assert page_number_type.get(qn("w:start")) == "1"
    assert doc.styles["Normal"].font.size.pt == 11
    for table in doc.tables:
        grid_widths = [int(node.get(qn("w:w"))) for node in table._tbl.tblGrid]
        assert sum(grid_widths) == CONTENT_WIDTH_DXA
        for row in table.rows:
            cell_widths = [int(cell._tc.tcPr.tcW.get(qn("w:w"))) for cell in row.cells]
            assert cell_widths == grid_widths


def main() -> None:
    args = parse_args()
    text = args.input.read_text(encoding="utf-8")
    metadata, body = parse_front_matter(text)
    doc = Document()
    configure_document(doc)
    add_cover(doc, metadata)
    build_from_markdown(doc, args.input, body)
    doc.core_properties.title = metadata.get("title", "LLM dialogue-marker commentary")
    doc.core_properties.subject = metadata.get("subtitle", "")
    doc.core_properties.author = ""
    doc.core_properties.keywords = "LLM, prompt sensitivity, sycophancy, dialogue markers, hidden states"
    audit_document(doc)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    doc.save(args.output)
    print(args.output)


if __name__ == "__main__":
    main()
