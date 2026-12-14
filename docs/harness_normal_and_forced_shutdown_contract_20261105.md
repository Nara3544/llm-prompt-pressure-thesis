# 正常終了とguard経路の停止証拠（DEC-0056）

2026-11-05。これは人工技術確認の受理仕様の明示訂正であり、科学的指標・生成条件・コード・期限を変更しない。旧Aの判定 `A_full_durable_shutdown_gate_complete=false`、capture failed_partial、shutdown_id 404を保持する。guard audit成功に読み替えない。

Aは通常controllerが完了した後、Notebook main-kernel finallyが公式unassignを要求する。source54以降はこの経路が独立guardの後片付けと競合し得る。実際の404原因・停止の排他的因果・精密な停止時刻は不明。最終checkpointと同じPC ACKのDrive受理原本は、この終了要求より前に永続化されている。

旧source65 runbookの全case共通のDrive shutdown原本要求を、**親Notebookが正常完了を終了するAに限って**以下で置き換える。これは旧要求の暗黙撤回ではなく、後続独立点検を要する工程仕様v2として記録する。

Aの必要十分な技術証拠:

- 固定source19/profileB/同VM/不変manifest・元entry14400・auth300/clear・L4 host宣言原本。
- 5→10人工rows、input/token/hidden/prefix seal、2つの実PC ZIP、既存verifierが作ったそのままのACKとDrive受理原本の全文一致。
- legacy ACK時刻と後続Drive readbackを分離し、各 accepted_drive_receipt/readback_verified、Gate.finish_ackのepoch/mono元600検査を通ったindex2/completedを確認。
- private Driveに保存された実行Notebookの**実kernel終了要求分類**とraw Gate completedをPCへ回収しhash固定。helper返却だけでは停止証明にしない。
- 同caseの外部active-session0観測、手動終了なし、事前登録した観測窓を照合。精密停止時間や唯一の停止原因は主張しない。

新しい受理名は `A_roundtrip_and_normal_kernel_cleanup_v2`。旧full判定は残し、A_guard_Drive_audit_verifiedはfalse/unavailableのままとする。元Drive停止原本が必須だった旧仕様を満たしたとは記載しない。

Bは完了後もguardを待つ設計なので、このA例外を適用しない。容量結果3サイズ/固定ID/両方向実bytes/SHA/PC receipt/上限+1API0/共通600に加え、容量結果を含むguardのDrive停止原本と外部session0を要求する。

C実600無ACKとD別VM残60は、独立guardが停止を支配する必要がある。契約元期限・ACK anchors・known controller/guard/dummy PIDbirth/group・元stop outcome・固定safe Drive shutdown原本・外部actual0が必須。AのNotebook/kernel分類を代用しない。signal_sent_exit_not_provenをzombie等から成功へ書き換えない。Dは4h耐久ではない。

全requiredを満たすまで研究120を開始しない。v2受理によりcore19やモデル環境/55lock/科学条件/原600/14400/SDK90/audit10/helper20を変更しない。正常AとB/C/Dの異なる終了経路の証拠を明示して組み合わせる。実GPU/Torchモデル互換性のfresh検査はさらに別に必要。
