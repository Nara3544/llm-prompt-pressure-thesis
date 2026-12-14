# LFM3 RoPE互換性案（SETUP-0033、未登録の実行設定）

EXP-0106はモデル構築前に`rope_parameters`の完全一致ガードで停止した。実際のロード後辞書は保存されていない。固定wheelのソースから、元の2つのattention辞書にトップレベル`rope_theta=1000000.0`と`rope_type=default`が追加された可能性を推定する。これは実測値ではない。

この隔離案はLFM3の固定revision、Transformers 5.15.0、Torch 2.11.0+cu128、7ソースと異なる互換性ID/versionを前提にする。ロード済み属性と`to_dict`を元JSONとともに記録し、型を含めて一致する元辞書、または上記2値だけの追加を認識する。他のcheckpoint fieldを先に検査した後、元の辞書のdeep copyをモデル構築前に復元する。未知の差異は拒否し、以降の完全一致、モデル後の設定固定、キャッシュ前後・生成直前の検査を維持する。後から変異した場合に再復元しない。属性とシリアライズの値・hash・差分は診断イベントに記録する。

トップレベルの追加を許容したままにする案はgeneric schemaの誤分類を残すため採用しない。flatten、attention値変更、conv用RoPE追加、validation無効化、依存更新はしない。wheel SHAは契約の識別子であり、この候補単体はwheelの実バイトを検証しない。将来のlive gateで保存lockとwheel、7番目のinstalled source及び実行中moduleを検証することが必要である。旧v3の6ソースgateや旧permitはこの契約を承認しない。

`configs/colab/lfm3_compatibility_v2/`のsnapshot、差分、人工検査記録を参照。source-anchored fixtureはscalar/dict操作を模擬するもので公式moduleやnative configを実行しない。人工テスト成功は実機互換性または研究効果の証拠ではない。EXP-0104/0106は失敗のまま保持する。

将来の統合には独立受理、別の固定bundle/controller/live gateと新しい実験設定・permit・EXP登録、永続ストレージ所有確認、実際の補正前後診断が必要である。本作業では新EXP、再試行、upload、Colab、GPU、モデル呼出しを行わない。
