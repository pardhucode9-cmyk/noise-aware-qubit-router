9 chips, 215 bad connections in total. Each cell: share of bad connections found / false alarms per chip.

**What measurement errors do** (testing everything, starting from old data)

| Total shots | Perfect measurement | Real measurement errors, check-up ignores them | Real measurement errors, one extra reference batch |
|---|---|---|---|
| 0 | 0% / 0.0 | 0% / 0.0 | 0% / 0.0 |
| 40 | 72% / 3.6 | 75% / 7.3 | 63% / 5.2 |
| 80 | 80% / 2.2 | 83% / 6.0 | 70% / 4.0 |
| 160 | 87% / 1.6 | 91% / 5.2 | 78% / 2.5 |
| 320 | 92% / 1.2 | 95% / 4.9 | 85% / 1.7 |
| 640 | 94% / 0.9 | 98% / 4.7 | 90% / 1.1 |
| 1280 | 95% / 0.6 | 98% / 4.4 | 93% / 0.8 |

**Which way of testing is best?** (real measurement errors, with reference batch)

| Total shots | Test everything, ignore old data | Test everything, start from old data | Choose what to test, start from old data |
|---|---|---|---|
| 0 | 0% / 0.0 | 0% / 0.0 | 0% / 0.0 |
| 40 | 63% / 6.0 | 63% / 5.2 | 57% / 3.5 |
| 80 | 68% / 4.1 | 70% / 4.0 | 71% / 2.7 |
| 160 | 78% / 2.5 | 78% / 2.5 | 81% / 2.0 |
| 320 | 85% / 1.8 | 85% / 1.7 | 88% / 1.7 |
| 640 | 90% / 1.1 | 90% / 1.1 | 92% / 1.1 |
| 1280 | 93% / 0.8 | 93% / 0.8 | 94% / 0.8 |

**The same with perfect measurement** (the first version of this prototype)

| Total shots | Test everything, ignore old data | Test everything, start from old data | Choose what to test, start from old data |
|---|---|---|---|
| 0 | 0% / 0.0 | 0% / 0.0 | 0% / 0.0 |
| 40 | 72% / 3.9 | 72% / 3.6 | 62% / 2.0 |
| 80 | 81% / 2.4 | 80% / 2.2 | 81% / 1.5 |
| 160 | 86% / 1.4 | 87% / 1.6 | 89% / 1.0 |
| 320 | 92% / 1.2 | 92% / 1.2 | 92% / 0.7 |
| 640 | 95% / 0.9 | 94% / 0.9 | 95% / 0.4 |
| 1280 | 96% / 0.6 | 95% / 0.6 | 96% / 0.3 |

**Chip by chip at 320 shots** (testing everything, starting from old data)

| Chip | Qubits misread over 10% of the time | Perfect measurement | Real measurement errors, check-up ignores them | Real measurement errors, one extra reference batch |
|---|---|---|---|---|
| fez | 1 of 156 | 95% / 1.4 | 95% / 1.6 | 85% / 1.1 |
| marrakesh | 11 of 156 | 89% / 1.3 | 94% / 2.5 | 84% / 1.4 |
| brisbane | 7 of 127 | 85% / 1.2 | 89% / 3.3 | 79% / 1.6 |
| cusco | 48 of 127 | 90% / 1.1 | 97% / 24.7 | 72% / 3.7 |
| kawasaki | 8 of 127 | 90% / 1.0 | 97% / 1.9 | 86% / 1.2 |
| kyiv | 5 of 127 | 94% / 1.0 | 96% / 1.4 | 92% / 0.8 |
| quebec | 8 of 127 | 96% / 1.8 | 97% / 3.4 | 87% / 2.8 |
| torino | 20 of 133 | 96% / 1.2 | 97% / 3.3 | 92% / 1.5 |
| sherbrooke | 12 of 127 | 91% / 0.9 | 92% / 2.3 | 87% / 1.3 |

**Does it help the router?** 54 patches of 6 qubits, each with at least one bad connection, 4-qubit QFT.

| What the router knows | Mean fidelity | Gain over fewest SWAPs | 95% interval |
|---|---|---|---|
| nothing (fewest SWAPs) | 0.389 | - | - |
| old data only | 0.425 | +0.036 | -0.019 to +0.091 |
| check-up, 160 shots, perfect measurement | 0.516 | +0.126 | +0.071 to +0.188 |
| check-up, 160 shots, measurement errors ignored | 0.515 | +0.126 | +0.070 to +0.188 |
| check-up, 160 shots, with reference batch | 0.529 | +0.140 | +0.087 to +0.199 |
| perfect knowledge | 0.547 | +0.158 | +0.106 to +0.216 |
