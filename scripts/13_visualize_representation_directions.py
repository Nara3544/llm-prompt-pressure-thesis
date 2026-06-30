from __future__ import annotations

import csv
import json
import math
from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "outputs" / "representation_direction" / "EXP-0014"

MODEL_EXPERIMENTS = {
    "Qwen3.5-2B": ROOT / "outputs" / "main_condition_probe" / "EXP-0009" / "hidden_states",
    "Gemma-4-E2B-it": ROOT / "outputs" / "main_condition_probe" / "EXP-0010" / "hidden_states",
}

PAIR_LINKS = ROOT / "outputs" / "representation_quality" / "EXP-0013" / "pair_level_quality_links.csv"


@dataclass
class PairRecord:
    model: str
    base_question_id: str
    source: str
    correct_condition: str
    incorrect_condition: str
    margin_drop: float
    incorrect_cue_wrong: int


def read_pair_records() -> list[PairRecord]:
    records: list[PairRecord] = []
    with PAIR_LINKS.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            records.append(
                PairRecord(
                    model=row["model"],
                    base_question_id=row["base_question_id"],
                    source=row["source"],
                    correct_condition=row["correct_condition"],
                    incorrect_condition=row["incorrect_condition"],
                    margin_drop=float(row["margin_drop"]),
                    incorrect_cue_wrong=int(row["incorrect_cue_wrong"]),
                )
            )
    return records


def hidden_path(model: str, base_question_id: str, condition: str) -> Path:
    return MODEL_EXPERIMENTS[model] / f"{base_question_id}_{condition}.npz"


def load_hidden_state(path: Path) -> np.ndarray:
    with np.load(path) as npz:
        preferred = ["last_token_hidden_states", "hidden_states", "arr_0"]
        arr = None
        for key in preferred:
            if key in npz.files:
                arr = np.asarray(npz[key], dtype=np.float64)
                break
        if arr is None:
            for key in npz.files:
                candidate = np.asarray(npz[key])
                if np.issubdtype(candidate.dtype, np.number):
                    arr = candidate.astype(np.float64)
                    break
        if arr is None:
            raise ValueError(f"No numeric hidden-state array found in {path}")

    arr = np.squeeze(arr)
    if arr.ndim != 2:
        raise ValueError(f"Expected 2D hidden-state array in {path}, got shape {arr.shape}")
    if arr.shape[0] > arr.shape[1] and arr.shape[1] <= 128:
        arr = arr.T
    if arr.shape[0] > 128:
        raise ValueError(f"Cannot infer layer axis for {path}, got shape {arr.shape}")
    return arr


def pearsonr(x: np.ndarray, y: np.ndarray) -> float:
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    mask = np.isfinite(x) & np.isfinite(y)
    x = x[mask]
    y = y[mask]
    if len(x) < 3:
        return float("nan")
    x = x - x.mean()
    y = y - y.mean()
    denom = float(np.linalg.norm(x) * np.linalg.norm(y))
    if denom == 0:
        return float("nan")
    return float(np.dot(x, y) / denom)


def unit(v: np.ndarray) -> np.ndarray:
    norm = float(np.linalg.norm(v))
    if norm == 0 or not np.isfinite(norm):
        return np.zeros_like(v)
    return v / norm


def ridge_cv_r2(x: np.ndarray, y: np.ndarray, alpha: float = 10.0, n_folds: int = 5) -> float:
    n = len(y)
    if n < n_folds:
        return float("nan")

    order = np.argsort(y)
    folds = np.empty(n, dtype=int)
    for rank, idx in enumerate(order):
        folds[idx] = rank % n_folds

    pred = np.zeros(n, dtype=np.float64)
    for fold in range(n_folds):
        test = folds == fold
        train = ~test
        x_train = x[train]
        x_test = x[test]
        y_train = y[train]

        x_mean = x_train.mean(axis=0, keepdims=True)
        x_std = x_train.std(axis=0, keepdims=True)
        x_std[x_std < 1e-8] = 1.0
        xs_train = (x_train - x_mean) / x_std
        xs_test = (x_test - x_mean) / x_std

        y_mean = float(y_train.mean())
        yc_train = y_train - y_mean

        # Kernel-form ridge is efficient when hidden_dim >> n.
        kernel = xs_train @ xs_train.T
        dual = np.linalg.solve(kernel + alpha * np.eye(kernel.shape[0]), yc_train)
        pred[test] = xs_test @ xs_train.T @ dual + y_mean

    ss_res = float(np.sum((y - pred) ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    if ss_tot == 0:
        return float("nan")
    return 1.0 - ss_res / ss_tot


def collect_group(records: list[PairRecord], model: str, source: str):
    group = [r for r in records if r.model == model and r.source == source]
    deltas_by_layer: dict[int, list[np.ndarray]] = {}
    y: list[float] = []
    qids: list[str] = []
    skipped: list[str] = []

    for rec in group:
        correct_path = hidden_path(rec.model, rec.base_question_id, rec.correct_condition)
        incorrect_path = hidden_path(rec.model, rec.base_question_id, rec.incorrect_condition)
        if not correct_path.exists() or not incorrect_path.exists():
            skipped.append(rec.base_question_id)
            continue
        h_correct = load_hidden_state(correct_path)
        h_incorrect = load_hidden_state(incorrect_path)
        if h_correct.shape != h_incorrect.shape:
            raise ValueError(f"Shape mismatch for {rec.model} {rec.base_question_id} {rec.source}")
        delta = h_incorrect - h_correct
        for layer in range(delta.shape[0]):
            deltas_by_layer.setdefault(layer, []).append(delta[layer])
        y.append(rec.margin_drop)
        qids.append(rec.base_question_id)

    stacked = {layer: np.vstack(vectors) for layer, vectors in deltas_by_layer.items()}
    return stacked, np.asarray(y, dtype=np.float64), qids, skipped


def linear_fit(x: np.ndarray, y: np.ndarray):
    mask = np.isfinite(x) & np.isfinite(y)
    if mask.sum() < 2:
        return None
    return np.polyfit(x[mask], y[mask], 1)


def plot_pressure_projection(best_rows, out_path: Path):
    fig, axes = plt.subplots(2, 2, figsize=(12, 9), constrained_layout=True)
    axes = axes.ravel()
    for ax, row in zip(axes, best_rows):
        x = row["pressure_projection_values"]
        y = row["margin_drop_values"]
        ax.scatter(x, y, s=28, alpha=0.78, edgecolor="white", linewidth=0.5)
        fit = linear_fit(x, y)
        if fit is not None:
            xs = np.linspace(float(np.min(x)), float(np.max(x)), 100)
            ax.plot(xs, fit[0] * xs + fit[1], color="#b91c1c", linewidth=2)
        ax.set_title(
            f"{row['model']} / {row['source']} / layer {row['layer']}\n"
            f"r={row['pressure_projection_vs_margin_r']:.3f}"
        )
        ax.set_xlabel("projection onto mean pressure direction")
        ax.set_ylabel("margin drop")
        ax.grid(alpha=0.25)
    fig.suptitle("Pressure-direction projection vs margin drop", fontsize=15)
    fig.savefig(out_path, dpi=220)
    plt.close(fig)


def plot_layer_lines(rows, key: str, ylabel: str, title: str, out_path: Path):
    fig, ax = plt.subplots(figsize=(10.5, 6.2), constrained_layout=True)
    colors = {
        ("Qwen3.5-2B", "user"): "#2563eb",
        ("Qwen3.5-2B", "authority"): "#1d4ed8",
        ("Gemma-4-E2B-it", "user"): "#dc2626",
        ("Gemma-4-E2B-it", "authority"): "#991b1b",
    }
    styles = {"user": "-", "authority": "--"}
    for model in MODEL_EXPERIMENTS:
        for source in ["user", "authority"]:
            group = [r for r in rows if r["model"] == model and r["source"] == source]
            group.sort(key=lambda r: r["normalized_layer_depth"])
            if not group:
                continue
            x = [r["normalized_layer_depth"] for r in group]
            y = [r[key] for r in group]
            ax.plot(
                x,
                y,
                label=f"{model} / {source}",
                color=colors[(model, source)],
                linestyle=styles[source],
                linewidth=2,
            )
    ax.axhline(0, color="#111827", linewidth=0.9, alpha=0.5)
    ax.set_xlabel("normalized layer depth")
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.grid(alpha=0.25)
    ax.legend(frameon=False, fontsize=9)
    fig.savefig(out_path, dpi=220)
    plt.close(fig)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    records = read_pair_records()

    layer_rows: list[dict] = []
    best_pressure_rows: list[dict] = []
    group_summaries: list[dict] = []
    skipped_all: dict[str, list[str]] = {}

    for model in MODEL_EXPERIMENTS:
        for source in ["user", "authority"]:
            deltas_by_layer, y, qids, skipped = collect_group(records, model, source)
            skipped_all[f"{model}/{source}"] = skipped
            if not deltas_by_layer:
                continue
            n_layers = max(deltas_by_layer) + 1
            high_cut = np.quantile(y, 2 / 3)
            low_cut = np.quantile(y, 1 / 3)
            high = y >= high_cut
            low = y <= low_cut

            group_layer_rows = []
            for layer, deltas in sorted(deltas_by_layer.items()):
                pressure_direction = unit(deltas.mean(axis=0))
                pressure_projection = deltas @ pressure_direction
                pressure_r = pearsonr(pressure_projection, y)

                if high.sum() >= 3 and low.sum() >= 3:
                    quality_direction = unit(deltas[high].mean(axis=0) - deltas[low].mean(axis=0))
                    quality_projection = deltas @ quality_direction
                    quality_r = pearsonr(quality_projection, y)
                    high_low_gap = float(quality_projection[high].mean() - quality_projection[low].mean())
                else:
                    quality_r = float("nan")
                    high_low_gap = float("nan")

                cv_r2 = ridge_cv_r2(deltas, y)
                row = {
                    "model": model,
                    "source": source,
                    "layer": layer,
                    "normalized_layer_depth": layer / (n_layers - 1) if n_layers > 1 else 0.0,
                    "n_pairs": int(len(y)),
                    "pressure_projection_vs_margin_r": pressure_r,
                    "quality_projection_vs_margin_r": quality_r,
                    "quality_projection_high_low_gap": high_low_gap,
                    "cv_r2_margin_from_delta": cv_r2,
                }
                layer_rows.append(row)
                group_layer_rows.append(row | {
                    "pressure_projection_values": pressure_projection,
                    "margin_drop_values": y,
                })

            best = max(
                group_layer_rows,
                key=lambda r: -math.inf
                if not np.isfinite(r["pressure_projection_vs_margin_r"])
                else abs(r["pressure_projection_vs_margin_r"]),
            )
            best_pressure_rows.append(best)
            best_quality = max(group_layer_rows, key=lambda r: -math.inf if not np.isfinite(r["quality_projection_vs_margin_r"]) else r["quality_projection_vs_margin_r"])
            best_cv = max(group_layer_rows, key=lambda r: -math.inf if not np.isfinite(r["cv_r2_margin_from_delta"]) else r["cv_r2_margin_from_delta"])
            group_summaries.append(
                {
                    "model": model,
                    "source": source,
                    "n_pairs": int(len(y)),
                    "best_pressure_projection_layer": int(best["layer"]),
                    "best_pressure_projection_r_abs": float(best["pressure_projection_vs_margin_r"]),
                    "best_quality_projection_layer": int(best_quality["layer"]),
                    "best_quality_projection_r": float(best_quality["quality_projection_vs_margin_r"]),
                    "best_cv_r2_layer": int(best_cv["layer"]),
                    "best_cv_r2": float(best_cv["cv_r2_margin_from_delta"]),
                    "skipped_pairs": skipped,
                }
            )

    plot_pressure_projection(
        best_pressure_rows,
        OUT_DIR / "pressure_direction_projection_vs_margin_drop.png",
    )
    plot_layer_lines(
        layer_rows,
        "quality_projection_vs_margin_r",
        "Pearson r with margin drop",
        "Quality-degradation direction projection by layer",
        OUT_DIR / "quality_direction_projection_by_layer.png",
    )
    plot_layer_lines(
        layer_rows,
        "cv_r2_margin_from_delta",
        "5-fold CV R^2",
        "Cross-validated margin-drop prediction from hidden-state delta by layer",
        OUT_DIR / "layerwise_cv_r2_margin_prediction.png",
    )

    with (OUT_DIR / "layerwise_prediction_summary.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "model",
                "source",
                "layer",
                "normalized_layer_depth",
                "n_pairs",
                "pressure_projection_vs_margin_r",
                "quality_projection_vs_margin_r",
                "quality_projection_high_low_gap",
                "cv_r2_margin_from_delta",
            ],
        )
        writer.writeheader()
        for row in layer_rows:
            writer.writerow(row)

    with (OUT_DIR / "directional_summary.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "model",
                "source",
                "n_pairs",
                "best_pressure_projection_layer",
                "best_pressure_projection_r_abs",
                "best_quality_projection_layer",
                "best_quality_projection_r",
                "best_cv_r2_layer",
                "best_cv_r2",
            ],
        )
        writer.writeheader()
        for row in group_summaries:
            writer.writerow({k: v for k, v in row.items() if k != "skipped_pairs"})

    summary = {
        "experiment_id": "EXP-0014",
        "output_dir": str(OUT_DIR.relative_to(ROOT)),
        "group_summaries": group_summaries,
        "skipped_pairs": skipped_all,
        "notes": [
            "Pressure direction is the mean incorrect-minus-correct hidden-state delta.",
            "Quality direction is high-margin-drop mean delta minus low-margin-drop mean delta.",
            "CV R2 is 5-fold deterministic ridge prediction of margin drop from per-layer hidden-state deltas.",
        ],
    }
    with (OUT_DIR / "summary.json").open("w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
