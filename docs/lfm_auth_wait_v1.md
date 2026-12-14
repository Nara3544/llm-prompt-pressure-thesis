# LFM実行ノートの認証待機変更

2026-11-04追記：その後、本人が操作時点でParameters・認証セルを続けて実行した試行は24.975秒で正常終了し、EXP-0113の8生成・保存・再開・独立監査まで完了した。成功した認証は元の120秒以内でもあるため、待機値の延長そのものが障害を解消したとは結論しない。詳細は `research_log.md` と `lfm_compatibility_EXP-0113_report.md` を参照する。

2026-11-04、SETUP-0035。EXP-0113の認証操作で、Google画面の操作と約121秒で終了する接続セルが行き違ったため、認証専用セルだけを別途検証した。

`configs/colab/lfm_auth_wait_v1/auth_cell.py` の変更は、実行用の先頭スイッチと `drive.mount("/content/drive", timeout_ms=300000)` の指定だけ。スイッチの即時リセット、マウント確認、完了表示を保持する。独立レビューで変更箇所を戻したASTが元セルと一致し、既存65ファイルの不変も確認された。

これはGoogle認証を人間が進めるための操作上の待機であり、生成token予算、入力context、モデル処理の1800秒上限、完了済み再開の120秒上限とは別である。モデル、データ、精度、推論用source、ZIP、両permitは変更していない。元の出荷Notebookをローカルに保持し、既存のDrive実行コピーにだけ受理済みセルを適用した。読み戻しではParametersのattemptと認証セル以外の21セルが同じであることを確認した。

Colabの待機引数は複数の内部段階で使われる可能性があり、総5分の強制終了とは扱わない。統括は認証開始要求から別に経過を監視し、450秒を過ぎても完了しなければ自分の実行環境の終了操作を開始する。操作や応答の遅延はこの時間に加わる。自動的なGPU終了や、実証済みの強制上限を主張しない。

成功条件は、ノート上に実際の `Mounted at /content/drive` と認証専用セルの完了表示があり、後続の固定gateも通ること。人間の「完了」連絡、Google画面の終了、クリック操作の成功だけでマウント成功としない。失敗後に同じattemptや未確認の処理を繰り返さない。

`ValueError: mount failed` は複数のDriveFS障害で使われるため、約121秒という実測値から原因をタイムアウトだけに確定できない。[公式実装](https://github.com/googlecolab/colabtools/blob/main/google/colab/drive.py)。ログイン期限やCookie制限も、表示上の候補であり今回の原因として未確定。ブラウザのCookie設定の自動読取はURLポリシーで拒否されたため、回避や設定変更はしていない。公式情報と診断は `outputs/coordination/lfm_rope_integration_20261104/auth_diagnosis/`、独立レビューは `outputs/harness_review/SETUP-0035/` を参照する。

この変更の受理はsoftwareの範囲に限る。認証やLFMの互換性の成功、圧力・感謝・回復効果の証拠にはならない。
