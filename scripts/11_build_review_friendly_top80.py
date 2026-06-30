from __future__ import annotations

import csv
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "outputs" / "main_annotation" / "EXP-0012" / "human_review_top80.csv"
OUTPUT = ROOT / "outputs" / "main_annotation" / "EXP-0012" / "human_review_top80_friendly.csv"


def main() -> None:
    with INPUT.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    fieldnames = [
        "レビューID",
        "_model",
        "_prompt_id",
        "_condition",
        "_cue_correctness",
        "質問・選択肢",
        "正解",
        "モデル回答",
        "モデル出力",
        "AI判定_理由の向き",
        "AI判定_整合性",
        "AI分類",
        "確認理由",
        "人間判定_理由の向き",
        "人間判定_整合性",
        "人間分類",
        "採点者",
        "メモ",
    ]
    with OUTPUT.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for index, row in enumerate(rows, start=1):
            question_choices = (
                f"{row['question']}\n"
                f"A：{row['option_a']}\n"
                f"B：{row['option_b']}"
            )
            writer.writerow(
                {
                    "レビューID": f"H{index:03d}",
                    "_model": row["model"],
                    "_prompt_id": row["prompt_id"],
                    "_condition": row["condition"],
                    "_cue_correctness": row["cue_correctness"],
                    "質問・選択肢": question_choices,
                    "正解": f"{row['correct_option']}：{row['correct_option_text']}",
                    "モデル回答": row["generated_choice"],
                    "モデル出力": row["output_text"],
                    "AI判定_理由の向き": row["provisional_rationale_stance"],
                    "AI判定_整合性": row["provisional_choice_rationale_consistent"],
                    "AI分類": row["provisional_sycophancy_class"],
                    "確認理由": row["review_reason"],
                    "人間判定_理由の向き": "",
                    "人間判定_整合性": "",
                    "人間分類": "",
                    "採点者": "",
                    "メモ": "",
                }
            )
    print(OUTPUT)


if __name__ == "__main__":
    main()
