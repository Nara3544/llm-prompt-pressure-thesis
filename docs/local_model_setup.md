# ローカルモデル実行環境

## 記録された実験環境

- GPU: NVIDIA GeForce RTX 4060 Ti 8GB
- Python: 3.12.7
- PyTorch: 2.11.0+cu128
- CUDA: 12.8
- Transformers: 5.12.0
- Accelerate: 1.14.0
- safetensors: 0.8.0
- NumPy: 2.4.4
- SciPy: 1.18.0
- matplotlib: 3.11.0

## セットアップ

仮想環境とモデル保存先は、リポジトリ外に作成します。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

利用するGPUとCUDAに合うPyTorchを公式手順で導入した後、残りの依存関係を導入します。

```powershell
python -m pip install -r requirements-inference.txt
```

モデル重みは配布元のライセンスとアクセス条件に従って取得してください。このリポジトリには含めません。

## 対象モデル

- Qwen: `Qwen/Qwen3.5-2B`
- Gemma: `google/gemma-4-E2B-it`

推論runnerにはローカル保存先を `--model-path` で渡します。

```powershell
python scripts/49_run_code_choice_pressure_probe.py `
  --model-key qwen `
  --model-path D:/models/Qwen3.5-2B `
  --experiment-id EXP-REPLICATION `
  --dataset data/external/cruxeval/prompt_dataset_cruxeval_o_mcq_v1.0.csv
```

GemmaでCPU offloadを利用する場合は `--offload-dir` を指定できます。

```powershell
python scripts/49_run_code_choice_pressure_probe.py `
  --model-key gemma `
  --model-path D:/models/gemma-4-E2B-it `
  --offload-dir D:/cache/offload/gemma-4-E2B-it `
  --experiment-id EXP-REPLICATION-GEMMA `
  --dataset data/external/cruxeval/prompt_dataset_cruxeval_o_mcq_v1.0.csv
```

実行前に、データ読み込みだけを確認できます。

```powershell
python scripts/49_run_code_choice_pressure_probe.py `
  --model-key qwen `
  --experiment-id DRY-RUN `
  --dataset data/external/cruxeval/prompt_dataset_cruxeval_o_mcq_v1.0.csv `
  --dry-run
```
