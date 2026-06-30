# ローカルモデル環境

## 実行環境

- GPU: NVIDIA GeForce RTX 4060 Ti 8GB
- NVIDIA driver: 595.97
- Python: 3.12
- 仮想環境: `C:\Users\kense\AI\envs\llm-study`
- モデル保存先: `C:\Users\kense\AI\models`
- Hugging Face cache: `C:\Users\kense\AI\cache`

## 導入済み主要パッケージ

- PyTorch 2.11.0 + CUDA 12.8
- torchvision 0.26.0
- Transformers 5.12.0
- Accelerate 1.14.0
- Hugging Face Hub 1.20.1
- safetensors 0.8.0
- pandas 3.0.3
- SciPy 1.18.0
- scikit-learn 1.9.0
- statsmodels 0.14.6
- matplotlib 3.11.0
- seaborn 0.13.2
- pyarrow 24.0.0

CUDAはPyTorchから利用可能で、RTX 4060 Tiが認識されている。

## ダウンロード済みモデル

- `C:\Users\kense\AI\models\Qwen3.5-2B`
  - 公式ID: `Qwen/Qwen3.5-2B`
- `C:\Users\kense\AI\models\gemma-4-E2B-it`
  - 公式ID: `google/gemma-4-E2B-it`

モデルはOneDriveおよびGitの管理対象外に置く。

## 仮想環境のPython

```powershell
& 'C:\Users\kense\AI\envs\llm-study\Scripts\python.exe' --version
```

## 今後の検証

1. Qwen3.5 2BをBF16でGPUへロードする。
2. 1プロンプトの生成、logit、全層hidden stateを取得する。
3. Gemma 4 E2BをCPU offload併用でロードする。
4. 同一プロンプトで同じ出力形式を取得する。
5. VRAM、RAM、実行時間を記録する。
