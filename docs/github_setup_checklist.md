# GitHub Setup Checklist

最終更新: 2026-06-30

## 目的

このチェックリストは、卒論研究フォルダを安全に GitHub 管理するための手順をまとめる。目的は、研究ログ、コード、データセット、論文ドラフトを失わず、巨大な hidden state やモデルファイルを誤って GitHub に上げないことである。

## 現状

- GitHub connector: 利用可能
- GitHub account: `Nara3544`
- Repository: `Nara3544/llm-prompt-pressure-thesis`
- Repository URL: `https://github.com/Nara3544/llm-prompt-pressure-thesis`
- Visibility: private
- Branch: `main`
- Initial commit: `b39134ed63c70dd1411fffcce12948b773d52f18`
- Local `git`: PowerShell の PATH では未検出
- Local `gh`: 未検出
- GitHub Desktop: インストール済み
- GitHub Desktop bundled Git: 利用可能
- `.gitignore`: 作成済み
- `.gitattributes`: 作成済み
- `README.md`: 作成済み
- Codex Git helper: `scripts/git_desktop.cmd`
- PowerShell helper: `scripts/00_git_desktop.ps1`（実行ポリシーで止まる環境では使わない）

## Codex から Git を使う方法

Codex の PowerShell では通常の `git` が PATH に入っていないため、GitHub Desktop に同梱されている Git を補助スクリプト経由で使う。PowerShell の実行ポリシーに影響されにくい `scripts/git_desktop.cmd` を通常の入口にする。

```powershell
.\scripts\git_desktop.cmd --version
.\scripts\git_desktop.cmd status --short
```

通常の Git コマンドは、先頭の `git` をこのスクリプトに置き換えて実行する。

```powershell
.\scripts\git_desktop.cmd add docs/research_log.md
.\scripts\git_desktop.cmd commit -m "Record setup change"
.\scripts\git_desktop.cmd push
```

## 手順

### 1. Git for Windows をインストールする場合

GitHub Desktop 付属 Git で運用できるため必須ではない。ただし、通常の PowerShell から `git` を直接使いたい場合は Git for Windows をインストールする。インストール後、新しい PowerShell で以下が通ることを確認する。

```powershell
git --version
```

### 2. GitHub Desktop または GitHub CLI をインストール

初心者向けには GitHub Desktop を推奨する。CLI で進める場合は GitHub CLI を入れて、以下を確認する。

```powershell
gh --version
gh auth status
```

### 3. GitHub に private repository を作成

作成済み:

- `llm-prompt-pressure-thesis`

候補として検討した名前:

- `llm-prompt-pressure-thesis`
- `dialogic-stabilization-llm-study`
- `graduation-thesis-llm-hidden-state`

推奨設定:

- Visibility: private
- README: 作成しない
- `.gitignore`: 作成しない
- License: なし、または後で選ぶ

ローカルにすでに `README.md` と `.gitignore` があるため、GitHub 側では空のリポジトリを作る。

GitHub Desktop で進める場合:

1. GitHub Desktop を開く。
2. `File` -> `Add local repository...` を選ぶ。
3. フォルダとして `C:\Users\kense\OneDrive\ドキュメント\卒論２` を選ぶ。
4. Git repository ではないと言われた場合は、`create a repository` を選ぶ。
5. Name は英数字のリポジトリ名にする。例: `llm-prompt-pressure-thesis`
6. Local path はこの卒論フォルダのままにする。
7. GitHub に publish するときは `Keep this code private` をオンにする。

### 4. ローカル Git 初期化

完了済み。今後状態確認をする場合は以下を実行する。

```powershell
.\scripts\00_git_desktop.ps1 status --short
```

`.git` フォルダが空のように見える場合は、初期化で正常な Git 管理状態にする。

### 5. 除外設定の確認

以下が `git status` に出ないことを確認する。

- `outputs/**/hidden_states/`
- `outputs/**/*.npz`
- `outputs/**/*.npy`
- `__pycache__/`
- `.tmp/`
- model weight files

以下は出てよい。

- `docs/*.md`
- `scripts/*.py`
- `data/**/*.csv`
- `README.md`
- `.gitignore`
- `.gitattributes`
- 小さな summary `.json` / `.csv`
- 論文用の `.png` 図表

### 6. 初回 commit

完了済み。初回 commit は `b39134ed63c70dd1411fffcce12948b773d52f18`。

`outputs/` は最初から全部 add しない。必要な図表や summary だけ後で選んで追加する。

### 7. GitHub remote を追加して push

完了済み。remote は以下。

```powershell
origin https://github.com/Nara3544/llm-prompt-pressure-thesis.git
```

### 8. 研究ログ更新

`docs/research_log.md` の `SETUP-0002` に GitHub Desktop セットアップ完了と補助スクリプト導入を記録する。

## 注意

モデル本体、Hugging Face cache、raw hidden states は GitHub に入れない。必要になった場合は、通常の Git ではなく Git LFS、外部ストレージ、またはローカル保存方針を別途決める。
