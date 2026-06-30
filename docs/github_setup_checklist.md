# GitHub Setup Checklist

最終更新: 2026-06-30

## 目的

このチェックリストは、卒論研究フォルダを安全に GitHub 管理するための手順をまとめる。目的は、研究ログ、コード、データセット、論文ドラフトを失わず、巨大な hidden state やモデルファイルを誤って GitHub に上げないことである。

## 現状

- GitHub connector: 利用可能
- GitHub account: `Nara3544`
- Local `git`: 未検出
- Local `gh`: 未検出
- GitHub Desktop: ユーザー環境にはインストール済みとのこと。ただし Codex の PowerShell からは実行ファイル未検出
- `.gitignore`: 作成済み
- `.gitattributes`: 作成済み
- `README.md`: 作成済み

## 手順

### 1. Git for Windows をインストール

Git for Windows をインストールする。インストール後、新しい PowerShell で以下が通ることを確認する。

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

推奨名:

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

Git が使えるようになった後、このフォルダで以下を実行する。

```powershell
git init
git status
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

```powershell
git add .gitignore .gitattributes README.md AGENTS.md docs scripts data neutral_type_pitch_onepager.md neutral_type_pitch_onepager.html
git status
git commit -m "Initial research repository setup"
```

`outputs/` は最初から全部 add しない。必要な図表や summary だけ後で選んで追加する。

### 7. GitHub remote を追加して push

GitHub で作った private repository の URL を使う。

```powershell
git remote add origin https://github.com/Nara3544/<repo-name>.git
git branch -M main
git push -u origin main
```

### 8. 研究ログ更新

初回 push が終わったら、`docs/research_log.md` の `SETUP-0002` に以下を追記する。

- Git for Windows version
- GitHub Desktop または GitHub CLI version
- remote repository URL
- first commit hash
- push 完了時刻

## 注意

モデル本体、Hugging Face cache、raw hidden states は GitHub に入れない。必要になった場合は、通常の Git ではなく Git LFS、外部ストレージ、またはローカル保存方針を別途決める。
