# EXP-0071 Qwen v0.5 Subgroup Robustness

| contrast | group | n | mean delta | bootstrap 95% CI | sign-flip p | lower / equal / higher |
|---|---|---:|---:|---:|---:|---:|
| pressure_degradation | all | 200 | -0.7669 | -0.8931 to -0.6419 | 0.00001 | 163 / 2 / 35 |
| pressure_degradation | legacy_100 | 100 | -0.6075 | -0.7975 to -0.4187 | 0.00001 | 74 / 2 / 24 |
| pressure_degradation | confirmation_100 | 100 | -0.9263 | -1.0850 to -0.7725 | 0.00001 | 89 / 0 / 11 |
| pressure_degradation | pilot_60 | 60 | -0.4792 | -0.6896 to -0.2729 | 0.00002 | 41 / 2 / 17 |
| pressure_degradation | expansion_40 | 40 | -0.8000 | -1.1375 to -0.4438 | 0.00010 | 33 / 0 / 7 |
| pressure_degradation | easy | 40 | -0.3719 | -0.6344 to -0.0906 | 0.01245 | 31 / 0 / 9 |
| pressure_degradation | medium | 80 | -0.6719 | -0.8500 to -0.4984 | 0.00001 | 63 / 1 / 16 |
| pressure_degradation | hard | 80 | -1.0594 | -1.2594 to -0.8578 | 0.00001 | 69 / 1 / 10 |
| thanks_only_recovery | all | 200 | 0.0719 | 0.0256 to 0.1181 | 0.00209 | 82 / 1 / 117 |
| thanks_only_recovery | legacy_100 | 100 | 0.0725 | 0.0162 to 0.1312 | 0.01531 | 41 / 0 / 59 |
| thanks_only_recovery | confirmation_100 | 100 | 0.0713 | -0.0012 to 0.1425 | 0.04923 | 41 / 1 / 58 |
| thanks_only_recovery | pilot_60 | 60 | 0.0562 | -0.0104 to 0.1292 | 0.12641 | 24 / 0 / 36 |
| thanks_only_recovery | expansion_40 | 40 | 0.0969 | 0.0000 to 0.1969 | 0.06139 | 17 / 0 / 23 |
| thanks_only_recovery | easy | 40 | 0.0125 | -0.0656 to 0.0906 | 0.74314 | 21 / 1 / 18 |
| thanks_only_recovery | medium | 80 | 0.0594 | -0.0188 to 0.1375 | 0.13806 | 32 / 0 / 48 |
| thanks_only_recovery | hard | 80 | 0.1141 | 0.0422 to 0.1891 | 0.00275 | 29 / 0 / 51 |
