"""docs/thesis/ の各ファイルから、卒論の全文版と圧縮版を作り、Google ドライブに置く。

  python scripts/build_thesis_drive.py

- 本文中の {{T:id}}・{{F:id}} は、初出順に「表1」「表2」…、「図1」「図2」…に置き換わる。
  表の中身は 07_tables.md、図は 08_figures.md（画像は scripts/90_thesis_figures.py で描く）。
- 引用された表・図だけが、巻末の「表」「図」に番号順で並ぶ。
- 出力（毎回同じファイル名に上書き）：
    docs/thesis/thesis.md（全文の結合版）
    G:/マイドライブ/卒論_提出用/卒論_初稿_全文.docx、卒論_初稿_圧縮版.docx
    G:/マイドライブ/卒論_NotebookLM資料/卒論_本文.md・.docx、卒論_解説資料.md・.docx
"""
import re
import tempfile
from pathlib import Path

from md2docx import build

ROOT = Path(__file__).resolve().parents[1]
THESIS = ROOT / "docs/thesis"
DRIVE = Path("G:/マイドライブ")
SUBMIT = DRIVE / "卒論_提出用"
NOTEBOOK = DRIVE / "卒論_NotebookLM資料"
TITLE = "プロンプトの意見提示・圧力・丁寧さが大規模言語モデルの出力に与える影響（仮題）"
SUB = ["ピアレビュー用 初稿（2026年12月）", "氏名：奈良健成　　学籍番号：E231071"]
FULL = ["00_abstract", "01_introduction", "02_review_hypotheses", "03_model_data", "04_results", "05_conclusion", "06_references"]
# 圧縮版：全文版から次の節を丸ごと外すだけ（残す節の文章は全文版と同じ。書き直さない）
COMPACT_DROP = {"1.5", "2.4", "3.5", "4.1.3", "4.1.4", "4.2.5", "4.3.4", "5.1", "5.2", "5.3", "5.4"}
APPENDIX = ["09_appendix"]


def defs(name, kind):
    text = (THESIS / f"{name}.md").read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(rf"<!-- {kind}:(\S+) \| (.+?) -->\n(.*?)(?=\n<!-- {kind}:|\Z)", text, flags=re.S):
        out[m.group(1)] = (m.group(2).strip(), m.group(3).strip())
    return out


TABLES = defs("07_tables", "T")
FIGS = defs("08_figures", "F")


def drop_sections(text, drop):
    out, skip_level = [], None
    for ln in text.split("\n"):
        h = re.match(r"^(#{1,4}) ", ln)
        m = re.match(r"^(#{1,4}) (\d+(?:\.\d+)+) ", ln)
        if h and skip_level is not None and len(h.group(1)) <= skip_level:
            skip_level = None
        if m and skip_level is None and m.group(2) in drop:
            skip_level = len(m.group(1))
        if skip_level is None:
            out.append(ln)
    return "\n".join(out)


def assemble(names, appendix, drop=()):
    body = "\n\n---\n\n".join(drop_sections((THESIS / f"{n}.md").read_text(encoding="utf-8").strip(), drop) for n in names)
    order = {"T": [], "F": []}
    for kind, tid in re.findall(r"\{\{([TF]):([^}]+)\}\}", body):
        if tid not in order[kind]:
            order[kind].append(tid)
    for kind, reg in (("T", TABLES), ("F", FIGS)):
        missing = [t for t in order[kind] if t not in reg]
        if missing:
            raise SystemExit(f"undefined {kind}: {missing}")
    num = {(k, t): i + 1 for k in order for i, t in enumerate(order[k])}
    body = re.sub(r"\{\{([TF]):([^}]+)\}\}", lambda m: ("表" if m.group(1) == "T" else "図") + str(num[(m.group(1), m.group(2))]), body)
    tsec = "# 表\n\n" + "\n\n".join(f"**表{i + 1}　{TABLES[t][0]}**\n\n{TABLES[t][1]}" for i, t in enumerate(order["T"]))
    fsec = "# 図\n\n" + "\n\n".join(f"{FIGS[t][1].split(chr(10))[0]}\n\n**図{i + 1}　{FIGS[t][0]}**\n\n" +
                                   "\n".join(FIGS[t][1].split("\n")[1:]).strip() for i, t in enumerate(order["F"]))
    parts = [body, tsec, fsec] + [(THESIS / f"{n}.md").read_text(encoding="utf-8").strip() for n in appendix]
    text = "\n\n---\n\n".join(parts) + "\n"
    leftover = re.findall(r"\{\{[TF]:[^}]+\}\}", text)
    if leftover:
        raise SystemExit(f"unresolved: {leftover}")
    return text, len(order["T"]), len(order["F"])


def docx(text, out):
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "x.md"
        f.write_text(text, encoding="utf-8")
        build([str(f)], str(out), TITLE, SUB, img_base=THESIS)


SUBMIT.mkdir(exist_ok=True)
full, nt, nf = assemble(FULL, APPENDIX)
(THESIS / "thesis.md").write_text(f"# {TITLE}\n\n（全文の結合版：scripts/build_thesis_drive.py が各ファイルから自動生成。直すときは各ファイルを直す）\n\n" + full, encoding="utf-8")
docx(full, SUBMIT / "卒論_初稿_全文.docx")
compact, ct, cf = assemble(FULL, [], COMPACT_DROP)
docx(compact, SUBMIT / "卒論_初稿_圧縮版.docx")

(NOTEBOOK / "卒論_本文.md").write_text(f"# {TITLE}\n\n" + full, encoding="utf-8")
docx(full, NOTEBOOK / "卒論_本文.docx")
guide = THESIS / "解説資料.md"
(NOTEBOOK / "卒論_解説資料.md").write_text(guide.read_text(encoding="utf-8"), encoding="utf-8")
build([str(guide)], str(NOTEBOOK / "卒論_解説資料.docx"), "卒論 解説資料")
cnt = lambda t: len(re.sub(r"\s", "", t.split("\n# 参考文献")[0]))
print(f"full: body {cnt(full)} chars, tables {nt}, figures {nf}")
print(f"compact: body {cnt(compact)} chars, tables {ct}, figures {cf}")
