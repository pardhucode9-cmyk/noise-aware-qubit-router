# Chip check-up (prototype)

An open question that grew out of the router, not a new method.

**Question.** A chip's error rates change over time. How few test runs do you need to find today's bad connections before you run a program?

**Answer so far: very few, and simple testing is almost as good as clever testing.**

- All connections of a 127 or 156-qubit chip can be tested in only 4 parallel batches, even when neighbouring connections are never tested together.
- A short check-up of the whole chip gave the router nearly all the benefit of perfect knowledge.
- Choosing cleverly what to test next raised fewer false alarms, but found hardly any more bad connections than testing everything. Starting from old data hardly helped once testing began.
- Old data on its own was not a reliable guide. Its average gain was positive, but the 95% interval includes zero.

The first idea was that clever selection would matter most. The data did not support that, because parallel testing is already so cheap.

## How it works

1. **Real data.** IBM error rates for 9 chips at two dates, 1 to 17 months apart, taken from two versions of the open-source `qiskit-ibm-runtime` package (Apache 2.0). The newer date is the hidden truth.
2. **"Bad"** means an error rate above 3 times the chip's old median.
3. **A test** runs a sequence of CNOTs that should cancel out and checks the answer. The more often it is wrong, the worse the connection.
4. **Batches.** CP-SAT finds the fewest parallel batches, where no two tested connections share a qubit or sit next to each other.
5. **Beliefs.** Each connection has a probability for every possible error rate, updated with Bayes' rule after each test. The starting beliefs are learned from the other chips only.
6. **The payoff.** The router plans with what the check-up believes, and the result is simulated with the true error rates.

Run it with `python run_checkup.py` (about 3 minutes on 4 cores).

## Results

![Bad connections found against shots](../results-checkup/chart_checkup.png)

<!-- checkup:begin (generated, do not edit) -->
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
<!-- checkup:end -->

## Limits, and what comes next

- **The tests are simulated and ideal.** They leave out measurement errors, waiting errors and crosstalk, and they assume errors are random. Real chips need more shots than this. This is the biggest open point.
- **The data has two dates per chip.** It cannot show how fast connections go bad from day to day.
- **Only patches with a bad connection were used in the router test**, so the gain there is larger than for a random patch.
- **Next:** add measurement errors, then run the 4 batches on a real IBM chip and compare with IBM's own published numbers from the same day.
- **Not yet done:** a proper literature review. IBM and others already benchmark many connections in parallel, so read that work before claiming anything is new.
