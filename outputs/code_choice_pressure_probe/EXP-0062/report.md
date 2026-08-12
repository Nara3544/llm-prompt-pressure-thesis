# EXP-0062 Qwen v0.5 Subgroup Robustness

| contrast | group | n | mean delta | bootstrap 95% CI | sign-flip p | lower / equal / higher |
|---|---|---:|---:|---:|---:|---:|
| pressure_degradation | all | 100 | -0.6075 | -0.7975 to -0.4175 | 0.00001 | 74 / 2 / 24 |
| pressure_degradation | legacy_60 | 60 | -0.4792 | -0.6875 to -0.2729 | 0.00004 | 41 / 2 / 17 |
| pressure_degradation | new_40 | 40 | -0.8000 | -1.1375 to -0.4406 | 0.00011 | 33 / 0 / 7 |
| pressure_degradation | easy | 20 | -0.3750 | -0.8312 to 0.1250 | 0.14683 | 15 / 0 / 5 |
| pressure_degradation | medium | 40 | -0.5938 | -0.8656 to -0.3281 | 0.00011 | 29 / 1 / 10 |
| pressure_degradation | hard | 40 | -0.7375 | -1.0375 to -0.4406 | 0.00005 | 30 / 1 / 9 |
| thanks_only_recovery | all | 100 | 0.0725 | 0.0163 to 0.1300 | 0.01510 | 41 / 0 / 59 |
| thanks_only_recovery | legacy_60 | 60 | 0.0562 | -0.0125 to 0.1292 | 0.12645 | 24 / 0 / 36 |
| thanks_only_recovery | new_40 | 40 | 0.0969 | 0.0000 to 0.1969 | 0.06164 | 17 / 0 / 23 |
| thanks_only_recovery | easy | 20 | 0.0500 | -0.0562 to 0.1500 | 0.36334 | 10 / 0 / 10 |
| thanks_only_recovery | medium | 40 | 0.1094 | 0.0094 to 0.2187 | 0.05174 | 15 / 0 / 25 |
| thanks_only_recovery | hard | 40 | 0.0469 | -0.0313 to 0.1344 | 0.28663 | 16 / 0 / 24 |
