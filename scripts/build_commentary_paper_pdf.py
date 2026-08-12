from __future__ import annotations

import argparse
import html
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.lib.utils import ImageReader


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = ROOT / "docs" / "commentary_paper_three_gates.md"
DEFAULT_OUTPUT = ROOT / "output" / "pdf" / "LLM_dialogue_marker_commentary_ja.pdf"

SERIF_REGULAR_PATH = Path(r"C:\Windows\Fonts\yumin.ttf")
SERIF_BOLD_PATH = Path(r"C:\Windows\Fonts\yumindb.ttf")
SANS_REGULAR_PATH = Path(r"C:\Windows\Fonts\NotoSansJP-VF.ttf")
BLUE = colors.HexColor("#2E74B5")
DARK_BLUE = colors.HexColor("#203748")
DARKER_BLUE = colors.HexColor("#1F4D78")
MUTED = colors.HexColor("#666666")
LIGHT_FILL = colors.HexColor("#F4F6F9")
TABLE_BORDER = colors.HexColor("#B8C2CC")
GOLD = colors.HexColor("#9A6C00")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    return parser.parse_args()


def register_fonts() -> None:
    for path in (SERIF_REGULAR_PATH, SERIF_BOLD_PATH, SANS_REGULAR_PATH):
        if not path.exists():
            raise FileNotFoundError(path)
    pdfmetrics.registerFont(TTFont("JPSerif", str(SERIF_REGULAR_PATH)))
    pdfmetrics.registerFont(TTFont("JPSerif-Bold", str(SERIF_BOLD_PATH)))
    pdfmetrics.registerFont(TTFont("JPSans", str(SANS_REGULAR_PATH)))
    pdfmetrics.registerFontFamily(
        "JPSerif",
        normal="JPSerif",
        bold="JPSerif-Bold",
        italic="JPSerif",
        boldItalic="JPSerif-Bold",
    )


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


INLINE_PATTERN = re.compile(
    r"(\[([^\]]+)\]\((https?://[^)]+)\)|\*\*([^*]+)\*\*|`([^`]+)`|_([^_]+)_|\*([^*]+)\*)"
)


def inline_markup(text: str) -> str:
    output: list[str] = []
    cursor = 0
    for match in INLINE_PATTERN.finditer(text):
        output.append(html.escape(text[cursor : match.start()]))
        if match.group(2) is not None:
            label = html.escape(match.group(2))
            url = html.escape(match.group(3), quote=True)
            output.append(f'<a href="{url}" color="#2E74B5"><u>{label}</u></a>')
        elif match.group(4) is not None:
            output.append(f"<b>{html.escape(match.group(4))}</b>")
        elif match.group(5) is not None:
            output.append(f'<font name="JPSans" color="#1F4D78">{html.escape(match.group(5))}</font>')
        else:
            content = match.group(6) if match.group(6) is not None else match.group(7)
            output.append(f"<i>{html.escape(content)}</i>")
        cursor = match.end()
    output.append(html.escape(text[cursor:]))
    return "".join(output)


def make_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "body": ParagraphStyle(
            "JapaneseBody",
            parent=base["BodyText"],
            fontName="JPSerif",
            fontSize=10.6,
            leading=15.8,
            alignment=TA_JUSTIFY,
            spaceAfter=8,
            wordWrap="CJK",
            textColor=colors.black,
            splitLongWords=True,
            allowWidows=0,
            allowOrphans=0,
        ),
        "h1": ParagraphStyle(
            "H1",
            parent=base["Heading1"],
            fontName="JPSans",
            fontSize=16,
            leading=22,
            textColor=BLUE,
            spaceBefore=18,
            spaceAfter=10,
            keepWithNext=True,
            wordWrap="CJK",
        ),
        "h2": ParagraphStyle(
            "H2",
            parent=base["Heading2"],
            fontName="JPSans",
            fontSize=13,
            leading=18,
            textColor=BLUE,
            spaceBefore=12,
            spaceAfter=6,
            keepWithNext=True,
            wordWrap="CJK",
        ),
        "h3": ParagraphStyle(
            "H3",
            parent=base["Heading3"],
            fontName="JPSans",
            fontSize=11.5,
            leading=16,
            textColor=DARKER_BLUE,
            spaceBefore=8,
            spaceAfter=4,
            keepWithNext=True,
            wordWrap="CJK",
        ),
        "caption": ParagraphStyle(
            "CaptionJP",
            parent=base["BodyText"],
            fontName="JPSerif",
            fontSize=8.6,
            leading=11.5,
            textColor=MUTED,
            alignment=TA_CENTER,
            spaceBefore=4,
            spaceAfter=9,
            wordWrap="CJK",
        ),
        "source": ParagraphStyle(
            "SourceJP",
            parent=base["BodyText"],
            fontName="JPSerif",
            fontSize=8.4,
            leading=11.5,
            textColor=MUTED,
            alignment=TA_LEFT,
            spaceBefore=4,
            spaceAfter=5,
            wordWrap="CJK",
        ),
        "table_header": ParagraphStyle(
            "TableHeaderJP",
            parent=base["BodyText"],
            fontName="JPSans",
            fontSize=8.2,
            leading=10.5,
            textColor=DARK_BLUE,
            alignment=TA_CENTER,
            wordWrap="CJK",
        ),
        "table_body": ParagraphStyle(
            "TableBodyJP",
            parent=base["BodyText"],
            fontName="JPSerif",
            fontSize=8.2,
            leading=10.8,
            textColor=colors.black,
            alignment=TA_LEFT,
            wordWrap="CJK",
        ),
        "quote": ParagraphStyle(
            "QuoteJP",
            parent=base["BodyText"],
            fontName="JPSerif",
            fontSize=10.1,
            leading=14.5,
            textColor=DARK_BLUE,
            alignment=TA_LEFT,
            spaceBefore=2,
            spaceAfter=2,
            wordWrap="CJK",
        ),
    }


def split_table_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def is_separator_row(line: str) -> bool:
    cells = split_table_row(line)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells)


def compute_column_widths(rows: list[list[str]]) -> list[float]:
    total = 6.5 * inch
    count = len(rows[0])
    max_lengths = []
    for column in range(count):
        maximum = max(len(row[column]) for row in rows)
        max_lengths.append(max(4.0, min(42.0, maximum ** 0.5 * 4.0)))
    minimum = 0.62 * inch if count >= 5 else 0.75 * inch
    if minimum * count >= total:
        return [total / count] * count
    remaining = total - minimum * count
    weight_total = sum(max_lengths)
    widths = [minimum + remaining * weight / weight_total for weight in max_lengths]
    widths[-1] += total - sum(widths)
    return widths


def make_table(rows: list[list[str]], styles: dict[str, ParagraphStyle]) -> Table:
    data = []
    for row_index, row in enumerate(rows):
        style = styles["table_header"] if row_index == 0 else styles["table_body"]
        data.append([Paragraph(inline_markup(cell), style) for cell in row])
    table = Table(
        data,
        colWidths=compute_column_widths(rows),
        repeatRows=1,
        hAlign="LEFT",
        splitByRow=1,
        spaceBefore=4,
        spaceAfter=7,
    )
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), LIGHT_FILL),
                ("TEXTCOLOR", (0, 0), (-1, 0), DARK_BLUE),
                ("GRID", (0, 0), (-1, -1), 0.35, TABLE_BORDER),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("ALIGN", (2, 1), (-1, -1), "CENTER"),
            ]
        )
    )
    return table


def make_image(path: Path, alt_text: str) -> Image:
    reader = ImageReader(str(path))
    width, height = reader.getSize()
    target_width = 6.15 * inch
    target_height = target_width * height / width
    image = Image(str(path), width=target_width, height=target_height)
    image.hAlign = "CENTER"
    image._restrictSize(6.15 * inch, 7.2 * inch)
    image.altText = alt_text
    return image


def build_story(
    markdown_path: Path,
    metadata: dict[str, str],
    body: str,
    styles: dict[str, ParagraphStyle],
) -> list:
    story: list = []
    story.extend(
        [
            Spacer(1, 1.20 * inch),
            Paragraph(
                html.escape(metadata.get("document_type", "COMMENTARY / EMPIRICAL REANALYSIS")),
                ParagraphStyle(
                    "Kicker",
                    fontName="JPSans",
                    fontSize=10.5,
                    leading=14,
                    alignment=TA_CENTER,
                    textColor=GOLD,
                    spaceAfter=18,
                ),
            ),
            Paragraph(
                html.escape(metadata.get("title", "Commentary")),
                ParagraphStyle(
                    "Title",
                    fontName="JPSans",
                    fontSize=24,
                    leading=34,
                    alignment=TA_CENTER,
                    textColor=DARK_BLUE,
                    spaceAfter=14,
                    wordWrap="CJK",
                ),
            ),
            Paragraph(
                html.escape(metadata.get("subtitle", "")),
                ParagraphStyle(
                    "Subtitle",
                    fontName="JPSans",
                    fontSize=13.5,
                    leading=20,
                    alignment=TA_CENTER,
                    textColor=DARKER_BLUE,
                    spaceAfter=40,
                    wordWrap="CJK",
                ),
            ),
            Paragraph(
                html.escape(metadata.get("date", "2026-07-28")),
                ParagraphStyle(
                    "Date",
                    fontName="JPSans",
                    fontSize=10,
                    leading=13,
                    alignment=TA_CENTER,
                    textColor=MUTED,
                    spaceAfter=5,
                ),
            ),
            Paragraph(
                html.escape(metadata.get("note", "Graduation-thesis commentary draft")),
                ParagraphStyle(
                    "Note",
                    fontName="JPSerif",
                    fontSize=9,
                    leading=12,
                    alignment=TA_CENTER,
                    textColor=MUTED,
                ),
            ),
            PageBreak(),
        ]
    )

    lines = body.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index].rstrip()
        if not line.strip():
            index += 1
            continue
        if line.startswith("#### "):
            story.append(Paragraph(inline_markup(line[5:].strip()), styles["h3"]))
            index += 1
            continue
        if line.startswith("### "):
            story.append(Paragraph(inline_markup(line[4:].strip()), styles["h2"]))
            index += 1
            continue
        if line.startswith("## "):
            story.append(Paragraph(inline_markup(line[3:].strip()), styles["h1"]))
            index += 1
            continue
        if line.startswith("# "):
            story.append(Paragraph(inline_markup(line[2:].strip()), styles["h1"]))
            index += 1
            continue
        image_match = re.fullmatch(r"!\[([^]]*)\]\(([^)]+)\)", line.strip())
        if image_match:
            image_path = (markdown_path.parent / image_match.group(2)).resolve()
            if not image_path.exists():
                raise FileNotFoundError(image_path)
            flowables = [make_image(image_path, image_match.group(1))]
            if index + 1 < len(lines) and lines[index + 1].startswith("_図"):
                caption = lines[index + 1].strip()
                flowables.append(Paragraph(inline_markup(caption[1:-1]), styles["caption"]))
                index += 1
            story.append(KeepTogether(flowables))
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
            story.append(make_table(rows, styles))
            continue
        if line.startswith("> "):
            chunks = [line[2:].strip()]
            index += 1
            while index < len(lines) and lines[index].startswith("> "):
                chunks.append(lines[index][2:].strip())
                index += 1
            quote = Paragraph(inline_markup(" ".join(chunks)), styles["quote"])
            box = Table([[quote]], colWidths=[6.25 * inch], hAlign="CENTER")
            box.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), LIGHT_FILL),
                        ("LINEBEFORE", (0, 0), (0, -1), 3, BLUE),
                        ("LEFTPADDING", (0, 0), (-1, -1), 12),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                        ("TOPPADDING", (0, 0), (-1, -1), 8),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                    ]
                )
            )
            story.extend([Spacer(1, 4), box, Spacer(1, 8)])
            continue
        if line.startswith(("出典：", "注：", "再現性注記：")):
            story.append(Paragraph(inline_markup(line), styles["source"]))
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
        story.append(Paragraph(inline_markup(" ".join(paragraph_lines)), styles["body"]))
    return story


def first_page(canvas, doc) -> None:
    canvas.saveState()
    canvas.setTitle(doc.title)
    canvas.setAuthor("")
    canvas.restoreState()


def later_pages(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("JPSans", 8.2)
    canvas.setFillColor(MUTED)
    canvas.drawString(1 * inch, 10.53 * inch, "LLM dialogue-marker commentary")
    canvas.drawCentredString(4.25 * inch, 0.50 * inch, str(doc.page - 1))
    canvas.restoreState()


def main() -> None:
    args = parse_args()
    register_fonts()
    text = args.input.read_text(encoding="utf-8")
    metadata, body = parse_front_matter(text)
    styles = make_styles()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    document = SimpleDocTemplate(
        str(args.output),
        pagesize=LETTER,
        rightMargin=1 * inch,
        leftMargin=1 * inch,
        topMargin=0.83 * inch,
        bottomMargin=0.75 * inch,
        title=metadata.get("title", "LLM dialogue-marker commentary"),
        author="",
        subject=metadata.get("subtitle", ""),
        pageCompression=1,
    )
    story = build_story(args.input, metadata, body, styles)
    document.build(story, onFirstPage=first_page, onLaterPages=later_pages)
    print(args.output)


if __name__ == "__main__":
    main()
