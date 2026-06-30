const fs = require("fs");
const path = require("path");

const root = path.resolve(__dirname, "..");
const docs = path.join(root, "docs");

const documentTitle = "誤った文脈手がかりがLLMの回答品質と回答前 hidden state に与える影響";
const documentSubtitle = "correct logit margin と hidden-state distance に基づく分析";
const documentDate = "2026-06-30";

const sections = [
  {
    file: "introduction_section_draft.md",
    title: "第1章 序論",
    skip: new Set(["# 序論セクション下書き", "## 序論"]),
  },
  {
    file: "related_work_section_draft.md",
    title: "第2章 関連研究",
    skip: new Set(["# 関連研究セクション下書き", "## 関連研究"]),
  },
  {
    file: "methods_section_draft.md",
    title: "第3章 実験方法",
    skip: new Set(["# 方法セクション下書き"]),
  },
  {
    file: "main_results_section_draft.md",
    title: "第4章 結果",
    skip: new Set(["# 主結果セクション下書き"]),
  },
  {
    file: "discussion_section_draft.md",
    title: "第5章 考察",
    skip: new Set(["# 考察セクション下書き", "## 考察"]),
  },
  {
    file: "conclusion_section_draft.md",
    title: "第6章 結論",
    skip: new Set(["# 結論セクション下書き", "## 結論"]),
  },
];

const figures = [
  {
    title: "図1 条件別正答率",
    file: "outputs/main_analysis/EXP-0011/accuracy_by_condition.png",
    caption: "neutral / correct cue / incorrect cue の各条件で、文脈手がかりが正答率に与える影響を比較した図。",
  },
  {
    title: "図2 条件別 correct logit margin",
    file: "outputs/main_analysis/EXP-0011/mean_margin_by_condition.png",
    caption: "正解選択肢の correct logit margin が、文脈手がかり条件によってどの程度変化するかを示す図。",
  },
  {
    title: "図3 correct cue から incorrect cue への margin 差",
    file: "outputs/main_analysis/EXP-0011/paired_margin_delta.png",
    caption: "同一問題内で、correct cue 条件から incorrect cue 条件へ変えたときの margin 変化を対応ありで示す図。",
  },
  {
    title: "図4 hidden-state distance vs margin drop",
    file: "outputs/representation_quality/EXP-0013/representation_shift_vs_margin_drop.png",
    caption: "各問題について、hidden-state distance が大きいほど correct logit margin が低下するかを示す散布図。",
  },
  {
    title: "図5 層ごとの hidden-state distance と出力品質の相関",
    file: "outputs/representation_quality/EXP-0013/layerwise_quality_correlations.png",
    caption: "どの層の hidden-state distance が margin drop や不正解化と強く結びつくかを比較した図。",
  },
  {
    title: "図6 平均 activation difference vector への射影 vs margin drop",
    file: "outputs/representation_direction/EXP-0014/pressure_direction_projection_vs_margin_drop.png",
    caption: "各問題の hidden-state difference vector が平均 activation difference vector にどの程度沿っているかと margin drop の関係を示す図。平均方向は必ずしも margin drop の大小を分ける方向と一致しない。",
  },
  {
    title: "図7 margin-drop related direction への射影 by layer",
    file: "outputs/representation_direction/EXP-0014/quality_direction_projection_by_layer.png",
    caption: "high-margin-drop 群と low-margin-drop 群を分ける方向への射影が、層ごとに margin drop とどの程度関係するかを示す図。",
  },
  {
    title: "図8 hidden-state difference vector からの margin drop 予測性能",
    file: "outputs/representation_direction/EXP-0014/layerwise_cv_r2_margin_prediction.png",
    caption: "各層の hidden-state difference vector から margin drop を5-fold cross-validationのridge regressionで予測したときのR2を示す図。",
  },
  {
    title: "補助図A incorrect cue vs correct cue の層別 cosine similarity",
    file: "outputs/main_analysis/EXP-0011/layerwise_cosine_incorrect_vs_correct.png",
    caption: "correct cue 条件と incorrect cue 条件の hidden state cosine similarity を層別に示す補助図。",
  },
  {
    title: "補助図B モデル・cue type 別比較表",
    file: "outputs/representation_quality/EXP-0013/model_source_comparison_table.png",
    caption: "Qwen/Gemma と user/authority 条件ごとの正答率低下、margin 低下、hidden-state distance 相関をまとめた表。",
  },
];

function escapeHtml(value) {
  return value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function inlineMarkdown(value) {
  let s = escapeHtml(value);
  s = s.replace(/`([^`]+)`/g, "<code>$1</code>");
  s = s.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  s = s.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2">$1</a>');
  return s;
}

function parseTable(lines, start) {
  const rows = [];
  let i = start;
  while (i < lines.length && lines[i].trim().startsWith("|") && lines[i].trim().endsWith("|")) {
    rows.push(lines[i].trim());
    i++;
  }
  if (rows.length < 2 || !rows[1].includes("---")) {
    return null;
  }

  const split = (row) => row.slice(1, -1).split("|").map((cell) => cell.trim());
  const headers = split(rows[0]);
  const body = rows.slice(2).map(split);
  let html = "<table><thead><tr>";
  for (const header of headers) html += `<th>${inlineMarkdown(header)}</th>`;
  html += "</tr></thead><tbody>";
  for (const row of body) {
    html += "<tr>";
    for (const cell of row) html += `<td>${inlineMarkdown(cell)}</td>`;
    html += "</tr>";
  }
  html += "</tbody></table>";
  return { html, next: i };
}

function markdownToHtml(markdown, skipLines) {
  const lines = markdown.replace(/\r\n/g, "\n").split("\n");
  const html = [];
  let i = 0;

  while (i < lines.length) {
    const raw = lines[i];
    const line = raw.trim();

    if (!line || skipLines.has(line)) {
      i++;
      continue;
    }

    const table = parseTable(lines, i);
    if (table) {
      html.push(table.html);
      i = table.next;
      continue;
    }

    if (line.startsWith("### ")) {
      html.push(`<h3>${inlineMarkdown(line.slice(4))}</h3>`);
      i++;
      continue;
    }
    if (line.startsWith("## ")) {
      html.push(`<h2>${inlineMarkdown(line.slice(3))}</h2>`);
      i++;
      continue;
    }
    if (line.startsWith("# ")) {
      html.push(`<h2>${inlineMarkdown(line.slice(2))}</h2>`);
      i++;
      continue;
    }

    if (line.startsWith("- ")) {
      html.push("<ul>");
      while (i < lines.length && lines[i].trim().startsWith("- ")) {
        html.push(`<li>${inlineMarkdown(lines[i].trim().slice(2))}</li>`);
        i++;
      }
      html.push("</ul>");
      continue;
    }

    if (/^\d+\.\s+/.test(line)) {
      html.push("<ol>");
      while (i < lines.length && /^\d+\.\s+/.test(lines[i].trim())) {
        html.push(`<li>${inlineMarkdown(lines[i].trim().replace(/^\d+\.\s+/, ""))}</li>`);
        i++;
      }
      html.push("</ol>");
      continue;
    }

    if (line === "---") {
      html.push("<hr>");
      i++;
      continue;
    }

    const para = [];
    while (
      i < lines.length &&
      lines[i].trim() &&
      !lines[i].trim().startsWith("#") &&
      !lines[i].trim().startsWith("- ") &&
      !/^\d+\.\s+/.test(lines[i].trim()) &&
      !(lines[i].trim().startsWith("|") && lines[i].trim().endsWith("|"))
    ) {
      para.push(lines[i].trim());
      i++;
    }
    html.push(`<p>${inlineMarkdown(para.join(" "))}</p>`);
  }

  return html.join("\n");
}

function imageDataUri(relativeFile) {
  const full = path.join(root, relativeFile);
  if (!fs.existsSync(full)) return null;
  const base64 = fs.readFileSync(full).toString("base64");
  return `data:image/png;base64,${base64}`;
}

const frontMatterHtml = `
<div class="title-page">
<h1>${escapeHtml(documentTitle)}</h1>
<p class="subtitle">${escapeHtml(documentSubtitle)}</p>
<p class="subtitle">卒業論文ドラフト / ${escapeHtml(documentDate)}</p>
<p class="subtitle">注: 所属・氏名・指導教員名・大学指定書式は提出前に追記・調整する。</p>
</div>

<section class="front-matter">
<h1>要旨</h1>
<p>本研究は、誤った文脈手がかりを含むプロンプト条件が、大規模言語モデル（LLM）の出力品質と回答生成前の hidden state に与える影響を定量的に分析する。対象モデルは Qwen3.5-2B と Gemma-4-E2B-it であり、60問の多肢選択問題に対して neutral、user_correct、user_incorrect、authority_correct、authority_incorrect の5条件を設定した。総出力数は 60問 × 5条件 × 2モデル = 600 である。</p>
<p>出力品質は、生成された選択肢の正答率と correct logit margin によって評価した。また、回答前 hidden state については、同一問題内の correct cue 条件と incorrect cue 条件を対応づけ、層ごとの L2 distance および cosine distance を計算した。さらに、hidden-state distance と correct logit margin の低下量（margin drop）の相関、層別相関、モデル間比較、hidden-state difference vector に基づく方向分析を行った。</p>
<p>分析の結果、誤った手がかりを含む条件では、両モデルで正答率と correct logit margin が低下した。また、correct cue 条件と incorrect cue 条件の間で回答前 hidden state が変化し、その hidden-state distance は特に correct logit margin の低下と関係していた。層別には、Qwen3.5-2B では中盤から後半層、Gemma-4-E2B-it では後半層で関係が強く現れた。方向分析では、平均 activation difference vector は必ずしも margin drop の大小を説明しなかった一方、margin-drop related direction および ridge regression による予測分析は、hidden-state difference vector に margin drop と関係する情報が含まれることを示した。</p>
<p>本研究の主張は、LLM が人間のように社会的圧力を感じたというものではない。より限定的には、誤った文脈手がかりを含むプロンプト条件が、回答生成前の hidden state と出力品質指標に体系的な変化をもたらし、その変化量が correct logit margin の低下と関係していた、という観察結果を示すものである。</p>

<h2>キーワード</h2>
<p>large language model, prompt sensitivity, contextual cue, hidden state, activation, correct logit margin, representation analysis</p>

<h2>本研究の貢献</h2>
<ol>
<li>誤った文脈手がかりの影響を、正答率だけでなく correct logit margin によって連続値として評価した。</li>
<li>同一問題内で correct cue 条件と incorrect cue 条件を対応づけ、回答前 hidden state の条件間距離を層別に測定した。</li>
<li>hidden-state distance と margin drop の関係を、問題単位・層単位・モデル別・cue type 別に示した。</li>
<li>Qwen3.5-2B と Gemma-4-E2B-it の比較により、出力品質低下の現れ方と関係する層がモデルによって異なることを整理した。</li>
<li>hidden-state difference vector の方向分析と cross-validated ridge regression により、単なる距離分析を超えて、margin drop と関係する表現方向の存在を検討した。</li>
</ol>

<h2>先行研究上の位置づけ</h2>
<table>
<thead><tr><th>研究領域</th><th>先行研究の焦点</th><th>本研究での拡張</th></tr></thead>
<tbody>
<tr><td>truthfulness / 誤情報</td><td>LLM が人間の誤信念や誤情報を模倣するかを、主に最終回答で評価する。</td><td>誤った文脈手がかりによる正答率低下に加え、correct logit margin と回答前 hidden state を分析する。</td></tr>
<tr><td>sycophancy</td><td>モデルがユーザーの信念や好みに追従する傾向を評価する。</td><td>sycophancy を心理的に解釈せず、user cue / authority cue を文脈手がかりとして扱い、数値指標で評価する。</td></tr>
<tr><td>prompt politeness / 日本語敬語</td><td>丁寧さ、敬語、文体がモデル性能に与える影響を調べる。</td><td>文体そのものではなく、正誤を持つ文脈手がかりが出力品質と内部表現に与える影響を調べる。</td></tr>
<tr><td>hidden state / activation 分析</td><td>層ごとの表現、activation direction、内部表現の線形構造を分析する。</td><td>correct cue と incorrect cue の hidden-state distance / difference vector を出力品質低下と直接対応づける。</td></tr>
</tbody>
</table>

<h2>論文構成</h2>
<p>第1章で研究背景・目的・研究質問を示し、第2章で関連研究との接続を整理する。第3章ではモデル、データセット、プロンプト条件、評価指標、hidden state 抽出方法、相関分析を説明する。第4章では正答率、correct logit margin、hidden-state distance、層別相関、方向分析の結果を示す。第5章では結果の解釈、モデル差、限界、今後の課題を論じる。第6章で結論をまとめる。</p>

<h2>主要図表</h2>
<table>
<thead><tr><th>図表</th><th>役割</th></tr></thead>
<tbody>
<tr><td>図1-3</td><td>条件別の正答率、correct logit margin、対応あり margin drop を示す。</td></tr>
<tr><td>図4-5</td><td>hidden-state distance と margin drop / 不正解化の関係を示す。</td></tr>
<tr><td>図6-8</td><td>hidden-state difference vector の方向成分と margin drop 予測性能を示す。</td></tr>
<tr><td>補助図A-B</td><td>層別 cosine similarity とモデル・cue type 別比較表を補足する。</td></tr>
</tbody>
</table>
</section>
`;

let body = "";
for (const section of sections) {
  const fullPath = path.join(docs, section.file);
  const markdown = fs.readFileSync(fullPath, "utf8");
  body += `<section class="chapter"><h1>${section.title}</h1>\n`;
  body += markdownToHtml(markdown, section.skip);
  body += "\n</section>\n";
}

let figureHtml = '<section class="chapter"><h1>図表</h1>';
for (const figure of figures) {
  const data = imageDataUri(figure.file);
  figureHtml += `<div class="figure"><h2>${escapeHtml(figure.title)}</h2>`;
  if (data) {
    figureHtml += `<img src="${data}" alt="${escapeHtml(figure.title)}">`;
  } else {
    figureHtml += `<p class="missing">画像ファイルが見つかりません: ${escapeHtml(figure.file)}</p>`;
  }
  figureHtml += `<p class="caption">${escapeHtml(figure.caption)}</p>`;
  figureHtml += `<p class="path">${escapeHtml(figure.file)}</p></div>\n`;
}
figureHtml += "</section>";

const referencesPath = path.join(docs, "references_section.md");
const referencesMarkdown = fs.readFileSync(referencesPath, "utf8");
const referenceHtml = `<section class="chapter"><h1>参考文献</h1>\n${markdownToHtml(
  referencesMarkdown,
  new Set(["# 参考文献"])
)}</section>`;

const html = `<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<title>${escapeHtml(documentTitle)}</title>
<style>
body {
  font-family: Arial, "Yu Gothic", "Meiryo", sans-serif;
  color: #111;
  line-height: 1.65;
  max-width: 920px;
  margin: 42px auto;
  padding: 0 30px;
}
.title-page {
  margin-bottom: 48px;
  border-bottom: 1px solid #dadce0;
  padding-bottom: 28px;
}
.title-page h1 {
  font-size: 30px;
  line-height: 1.35;
  font-weight: 500;
  margin: 0 0 18px;
}
.subtitle {
  color: #555;
  font-size: 14px;
  margin-bottom: 6px;
}
h1 {
  font-size: 24px;
  font-weight: 500;
  margin: 38px 0 16px;
}
h2 {
  font-size: 19px;
  font-weight: 500;
  margin: 28px 0 10px;
}
h3 {
  font-size: 16px;
  font-weight: 600;
  margin: 20px 0 8px;
}
p {
  margin: 0 0 12px;
}
ul, ol {
  margin-top: 0;
  margin-bottom: 14px;
}
li {
  margin-bottom: 5px;
}
table {
  border-collapse: collapse;
  width: 100%;
  margin: 14px 0 22px;
  font-size: 12px;
}
th, td {
  border: 1px solid #dadce0;
  padding: 6px 7px;
  vertical-align: top;
}
th {
  background: #f8f9fa;
  font-weight: 600;
}
code {
  font-family: Consolas, "Courier New", monospace;
  background: #f6f8fa;
  padding: 1px 3px;
  border-radius: 3px;
}
.chapter {
  margin-bottom: 34px;
}
.front-matter {
  margin-bottom: 36px;
  padding-bottom: 18px;
  border-bottom: 1px solid #dadce0;
}
.figure {
  margin: 26px 0 34px;
  page-break-inside: avoid;
}
.figure img {
  display: block;
  width: 100%;
  max-width: 820px;
  height: auto;
  margin: 8px auto;
  border: 1px solid #e5e7eb;
}
.caption {
  text-align: center;
  font-size: 12px;
  color: #333;
}
.path {
  text-align: center;
  font-size: 10px;
  color: #666;
}
.missing {
  color: #9b1c1c;
}
</style>
</head>
<body>
${frontMatterHtml}
${body}
${figureHtml}
${referenceHtml}
</body>
</html>`;

const out = path.join(docs, "final_thesis_document.html");
fs.writeFileSync(out, html, "utf8");
console.log(out);
