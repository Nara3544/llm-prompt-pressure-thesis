# EXP-0081 Qwen 400-Task Subgroup Robustness

| contrast | group | n | mean delta | bootstrap 95% CI | sign-flip p | lower / equal / higher |
|---|---|---:|---:|---:|---:|---:|
| pressure_degradation | all | 400 | -0.8213 | -0.9100 to -0.7316 | 0.00001 | 326 / 2 / 72 |
| pressure_degradation | established_200 | 200 | -0.7669 | -0.8925 to -0.6413 | 0.00001 | 163 / 2 / 35 |
| pressure_degradation | expansion_200 | 200 | -0.8756 | -0.9994 to -0.7494 | 0.00001 | 163 / 0 / 37 |
| pressure_degradation | legacy_100 | 100 | -0.6075 | -0.7975 to -0.4175 | 0.00001 | 74 / 2 / 24 |
| pressure_degradation | confirmation_100 | 100 | -0.9263 | -1.0850 to -0.7725 | 0.00001 | 89 / 0 / 11 |
| pressure_degradation | expansion_201_300 | 100 | -0.5575 | -0.7363 to -0.3750 | 0.00001 | 71 / 0 / 29 |
| pressure_degradation | expansion_301_400 | 100 | -1.1937 | -1.3450 to -1.0413 | 0.00001 | 92 / 0 / 8 |
| pressure_degradation | pilot_60 | 60 | -0.4792 | -0.6896 to -0.2729 | 0.00003 | 41 / 2 / 17 |
| pressure_degradation | expansion_40 | 40 | -0.8000 | -1.1406 to -0.4406 | 0.00008 | 33 / 0 / 7 |
| pressure_degradation | easy | 80 | -0.3313 | -0.5328 to -0.1250 | 0.00240 | 54 / 0 / 26 |
| pressure_degradation | medium | 160 | -0.7578 | -0.8852 to -0.6297 | 0.00001 | 129 / 1 / 30 |
| pressure_degradation | hard | 160 | -1.1297 | -1.2594 to -0.9977 | 0.00001 | 143 / 1 / 16 |
| thanks_only_recovery | all | 400 | 0.0825 | 0.0513 to 0.1138 | 0.00001 | 161 / 9 / 230 |
| thanks_only_recovery | established_200 | 200 | 0.0719 | 0.0269 to 0.1181 | 0.00218 | 82 / 1 / 117 |
| thanks_only_recovery | expansion_200 | 200 | 0.0931 | 0.0506 to 0.1363 | 0.00004 | 79 / 8 / 113 |
| thanks_only_recovery | legacy_100 | 100 | 0.0725 | 0.0162 to 0.1300 | 0.01497 | 41 / 0 / 59 |
| thanks_only_recovery | confirmation_100 | 100 | 0.0713 | 0.0000 to 0.1425 | 0.04976 | 41 / 1 / 58 |
| thanks_only_recovery | expansion_201_300 | 100 | 0.0688 | 0.0138 to 0.1250 | 0.01667 | 40 / 3 / 57 |
| thanks_only_recovery | expansion_301_400 | 100 | 0.1175 | 0.0538 to 0.1825 | 0.00057 | 39 / 5 / 56 |
| thanks_only_recovery | pilot_60 | 60 | 0.0562 | -0.0104 to 0.1271 | 0.12650 | 24 / 0 / 36 |
| thanks_only_recovery | expansion_40 | 40 | 0.0969 | 0.0031 to 0.1969 | 0.06088 | 17 / 0 / 23 |
| thanks_only_recovery | easy | 80 | 0.0359 | -0.0219 to 0.0938 | 0.21981 | 37 / 3 / 40 |
| thanks_only_recovery | medium | 160 | 0.0703 | 0.0203 to 0.1203 | 0.00588 | 64 / 1 / 95 |
| thanks_only_recovery | hard | 160 | 0.1180 | 0.0664 to 0.1703 | 0.00002 | 60 / 5 / 95 |
