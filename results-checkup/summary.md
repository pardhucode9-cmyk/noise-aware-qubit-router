9 chips, 215 bad connections in total. Each cell: share of bad connections found / false alarms per chip.

| Total shots | Test everything, ignore old data | Test everything, start from old data | Choose what to test, start from old data |
|---|---|---|---|
| 0 | 0% / 0.0 | 0% / 0.0 | 0% / 0.0 |
| 40 | 73% / 4.0 | 73% / 3.7 | 62% / 1.9 |
| 80 | 82% / 2.4 | 81% / 2.2 | 81% / 1.5 |
| 160 | 86% / 1.2 | 87% / 1.5 | 88% / 0.9 |
| 320 | 90% / 1.2 | 90% / 1.2 | 92% / 0.6 |
| 640 | 93% / 0.8 | 92% / 0.7 | 95% / 0.5 |
| 1280 | 95% / 0.5 | 95% / 0.6 | 96% / 0.5 |

**Does it help the router?** 54 patches of 6 qubits, each with at least one bad connection, 4-qubit QFT.

| What the router knows | Mean fidelity | Gain over fewest SWAPs | 95% interval |
|---|---|---|---|
| nothing (fewest SWAPs) | 0.372 | - | - |
| old data only | 0.425 | +0.053 | -0.002 to +0.110 |
| check-up, 160 shots | 0.535 | +0.163 | +0.106 to +0.227 |
| perfect knowledge | 0.546 | +0.174 | +0.117 to +0.237 |
