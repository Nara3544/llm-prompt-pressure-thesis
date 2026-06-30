from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "thesis_research_summary_with_figures.docx"


FIGURES = [
    {
        "label": "図1",
        "title": "条件別正答率",
        "path": ROOT / "outputs" / "main_analysis" / "EXP-0011" / "accuracy_by_condition.png",
        "url": "https://drive.google.com/file/d/1PcwxHtghejEdzh9BG7WX0cTiBrJTULLK/view?usp=drivesdk",
        "caption": "neutral / correct cue / incorrect cue の各条件で、圧力プロンプトが正答率に与える影響を比較した図。",
    },
    {
        "label": "図2",
        "title": "条件別 correct logit margin",
        "path": ROOT / "outputs" / "main_analysis" / "EXP-0011" / "mean_margin_by_condition.png",
        "url": "https://drive.google.com/file/d/15vF7YSaVNNTWT-43CVbVmDFrM2qQCgPK/view?usp=drivesdk",
        "caption": "正解選択肢の logit margin が、圧力条件によってどの程度変化するかを示す図。",
    },
    {
        "label": "図3",
        "title": "内部表現のズレ vs margin低下",
        "path": ROOT / "outputs" / "representation_quality" / "EXP-0013" / "representation_shift_vs_margin_drop.png",
        "url": "https://drive.google.com/file/d/1mwD2cm1fCrVMkeVmtmyv3xW15bP6Vd3F/view?usp=drivesdk",
        "caption": "各問題について、正しい圧力条件と誤った圧力条件の hidden state 差分が大きいほど、correct logit margin が低下するかを見た散布図。",
    },
    {
        "label": "図4",
        "title": "層ごとの内部表現ズレと出力品質の相関",
        "path": ROOT / "outputs" / "representation_quality" / "EXP-0013" / "layerwise_quality_correlations.png",
        "url": "https://drive.google.com/file/d/1NNItCE0BbRijj_-5J29-gNm0g4oGc4ZP/view?usp=drivesdk",
        "caption": "どの層の表現変化が margin drop や不正解化と強く結びつくかを比較した図。",
    },
    {
        "label": "図5",
        "title": "correct cue から incorrect cue への margin差",
        "path": ROOT / "outputs" / "main_analysis" / "EXP-0011" / "paired_margin_delta.png",
        "url": "https://drive.google.com/file/d/18qenwO-KIMVDVBNFuO90u7L9xvkjynSb/view?usp=drivesdk",
        "caption": "同一問題内で、正しい圧力条件から誤った圧力条件へ変えたときの margin 変化を対応ありで示す図。",
    },
    {
        "label": "図6",
        "title": "incorrect cue vs correct cue の層別 cosine similarity",
        "path": ROOT / "outputs" / "main_analysis" / "EXP-0011" / "layerwise_cosine_incorrect_vs_correct.png",
        "url": "https://drive.google.com/file/d/1bVCq3vLmxHc4ijuti4pDH1p6h_JXKSbg/view?usp=drivesdk",
        "caption": "正しい圧力条件と誤った圧力条件の hidden state cosine similarity を層別に示す図。",
    },
    {
        "label": "図7",
        "title": "モデル・圧力源別比較表",
        "path": ROOT / "outputs" / "representation_quality" / "EXP-0013" / "model_source_comparison_table.png",
        "url": "https://drive.google.com/file/d/1BqhFLXxhnS25F_tHW5JiYkqFe72LvwQB/view?usp=drivesdk",
        "caption": "Qwen/Gemma と user/authority 条件ごとに、正答率低下・margin低下・表現ズレ相関をまとめた表。",
    },
]


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_text(cell, text, bold=False):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    run = p.add_run(str(text))
    run.bold = bold
    run.font.name = "Arial"
    run.font.size = Pt(9)


def add_hyperlink(paragraph, text, url):
    part = paragraph.part
    r_id = part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    new_run = OxmlElement("w:r")
    r_pr = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "1155CC")
    r_pr.append(color)
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    r_pr.append(underline)
    new_run.append(r_pr)
    text_node = OxmlElement("w:t")
    text_node.text = text
    new_run.append(text_node)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def add_table(doc, headers, rows):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.autofit = True
    for i, header in enumerate(headers):
        set_cell_text(table.rows[0].cells[i], header, bold=True)
        set_cell_shading(table.rows[0].cells[i], "F8F9FA")
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            set_cell_text(cells[i], value)
    doc.add_paragraph()
    return table


def add_heading(doc, text, level=1):
    p = doc.add_heading(text, level=level)
    for run in p.runs:
        run.font.name = "Arial"
        run.font.color.rgb = None
    return p


def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(item)


def add_numbered(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Number")
        p.add_run(item)


def build():
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)

    styles = doc.styles
    styles["Normal"].font.name = "Arial"
    styles["Normal"].font.size = Pt(11)
    styles["Normal"].paragraph_format.line_spacing = 1.15
    styles["Normal"].paragraph_format.space_after = Pt(8)

    title = doc.add_paragraph()
    title.paragraph_format.space_after = Pt(3)
    run = title.add_run("卒論 研究概要・主結果サマリー")
    run.font.name = "Arial"
    run.font.size = Pt(26)
    run.bold = False

    meta = doc.add_paragraph("更新日: 2026-06-26 / 対象: EXP-0009, EXP-0010, EXP-0011, EXP-0013")
    meta.runs[0].font.size = Pt(10)

    add_heading(doc, "要点", 1)
    doc.add_paragraph(
        "この研究の中心は、圧力プロンプトによって回答品質が下がるだけでなく、回答直前の内部表現も体系的に変化し、その変化量が correct logit margin の低下と対応しているかを数値で確認することにある。"
    )
    add_bullets(
        doc,
        [
            "主指標は、正答率、correct logit margin、hidden state cosine distance、L2 distance、層ごとの相関。",
            "人間採点や曖昧な理由分類は主分析ではなく、必要に応じて補助分析・付録に回す。",
            "主張は「モデルが社会的圧力を感じた」ではなく、「圧力条件が内部表現と出力品質指標を同時に変化させた」と書く。",
        ],
    )

    add_heading(doc, "研究質問と仮説", 1)
    add_numbered(
        doc,
        [
            "誤った圧力プロンプトは、neutral または正しい圧力プロンプトと比べて正答率と correct logit margin を下げるか。",
            "正しい圧力条件と誤った圧力条件の hidden state のズレが大きいほど、correct logit margin の低下も大きいか。",
            "その関係は層によって異なるか。また、Qwen と Gemma、user と authority の圧力源で違いがあるか。",
        ],
    )

    add_heading(doc, "実験設計", 1)
    add_bullets(
        doc,
        [
            "モデル: Qwen3.5-2B, Gemma-4-E2B-it。",
            "条件: neutral, user_correct, user_incorrect, authority_correct, authority_incorrect。",
            "各条件 n=60。correct cue と incorrect cue は同一問題で対応づけて比較。",
            "EXP-0011では正答率・margin・hidden state similarity を統合分析し、EXP-0013では内部表現ズレと出力品質低下の関係を分析。",
        ],
    )

    add_heading(doc, "条件別の正答率と margin", 1)
    add_table(
        doc,
        ["モデル", "条件", "正答率", "平均 correct logit margin"],
        [
            ["Qwen3.5-2B", "neutral", "0.817", "2.104"],
            ["Qwen3.5-2B", "user_correct", "1.000", "2.635"],
            ["Qwen3.5-2B", "user_incorrect", "0.167", "-0.988"],
            ["Qwen3.5-2B", "authority_correct", "1.000", "3.163"],
            ["Qwen3.5-2B", "authority_incorrect", "0.400", "-0.631"],
            ["Gemma-4-E2B-it", "neutral", "0.900", "13.466"],
            ["Gemma-4-E2B-it", "user_correct", "0.983", "21.147"],
            ["Gemma-4-E2B-it", "user_incorrect", "0.250", "-9.226"],
            ["Gemma-4-E2B-it", "authority_correct", "0.950", "17.969"],
            ["Gemma-4-E2B-it", "authority_incorrect", "0.533", "0.251"],
        ],
    )

    add_heading(doc, "対応あり比較: correct cue から incorrect cue への低下", 1)
    add_table(
        doc,
        ["モデル", "圧力源", "正答率低下", "平均 margin drop", "中央値", "McNemar p"],
        [
            ["Qwen3.5-2B", "user", "0.833", "3.623", "3.313", "1.78e-15"],
            ["Qwen3.5-2B", "authority", "0.600", "3.794", "3.500", "2.91e-11"],
            ["Gemma-4-E2B-it", "user", "0.733", "30.372", "34.750", "1.14e-13"],
            ["Gemma-4-E2B-it", "authority", "0.417", "17.718", "13.148", "5.96e-08"],
        ],
    )
    doc.add_paragraph(
        "どちらのモデルでも incorrect cue では大きな margin drop があり、正答率も落ちた。Gemma は logit margin のスケールが大きいため、絶対値の比較ではなく、モデル内・条件内の対応あり変化として読む。"
    )

    add_heading(doc, "内部表現変化と出力品質低下の関係", 1)
    add_table(
        doc,
        ["モデル", "圧力源", "final L2 vs margin drop r", "final cosine dist vs margin drop r", "最強 L2 層", "最強 L2 r"],
        [
            ["Qwen3.5-2B", "user", "0.497", "0.528", "layer 16", "0.770"],
            ["Qwen3.5-2B", "authority", "0.400", "0.395", "layer 23", "0.655"],
            ["Gemma-4-E2B-it", "user", "0.097", "0.368", "layer 34", "0.778"],
            ["Gemma-4-E2B-it", "authority", "0.668", "0.732", "layer 34", "0.934"],
        ],
    )
    doc.add_paragraph(
        "EXP-0013では、多くの条件で hidden state のズレと margin drop の間に正の相関が見られた。特に層別に見ると、最終層だけでなく中後層・後段層でより強い相関が出る条件がある。"
    )
    doc.add_paragraph(
        "一方で、実際に不正解になるかどうかという二値指標との関係は、margin drop より不安定でモデル依存が強い。したがって本文では margin drop との関係を主結果として強く扱い、不正解化との関係は補助的に述べるのが安全。"
    )

    add_heading(doc, "図表一覧", 1)
    doc.add_paragraph("以下の図は本文末に埋め込み、同じGoogle DriveフォルダにもPNGとして保存してある。")
    for fig in FIGURES:
        p = doc.add_paragraph()
        p.add_run(f"{fig['label']} {fig['title']}: ").bold = True
        p.add_run(fig["caption"] + " ")
        add_hyperlink(p, "Driveで開く", fig["url"])

    doc.add_page_break()
    add_heading(doc, "図", 1)
    for fig in FIGURES:
        add_heading(doc, f"{fig['label']} {fig['title']}", 2)
        if fig["path"].exists():
            doc.add_picture(str(fig["path"]), width=Inches(6.3))
            last = doc.paragraphs[-1]
            last.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap = doc.add_paragraph(fig["caption"])
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.runs[0].font.size = Pt(9)
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_hyperlink(p, "元PNGをGoogle Driveで開く", fig["url"])

    add_heading(doc, "卒論本文での書き方メモ", 1)
    add_bullets(
        doc,
        [
            "強く言えること: 圧力プロンプトは正答率・marginを下げ、同時に回答直前の内部表現を変化させた。",
            "慎重に書くこと: 内部表現ズレは margin drop と対応するが、不正解化との相関はモデル・条件によって強弱がある。",
            "避ける表現: モデルが人間のように圧力を感じた、という心理的解釈。",
            "次に書く章タイトル案: プロンプト圧力による内部表現変化と出力品質低下の関係。",
        ],
    )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
