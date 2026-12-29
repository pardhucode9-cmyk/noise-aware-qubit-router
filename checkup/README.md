# Chip check-up (prototype)

An open question that grew out of the router, not a new method.

**Question.** A chip's error rates change over time. How few test runs do you need to find today's bad connections before you run a program?

**Answer so far, in simulation: a short check-up of everything is enough for the router, even with real measurement errors.**

- **Testing everything is cheap.** All connections of a 127 or 156-qubit chip fit in only 4 parallel batches, even when neighbouring connections are never tested together.
- **Ignoring measurement errors causes false alarms.** A misread qubit makes its healthy connections look bad. About half of these false alarms came from one chip, Cusco, where many qubits are read badly.
- **One extra batch fixes most of that.** A reference batch measures the qubits with no CNOTs, so any mistake is the measurement's fault. The price is that fewer bad connections are found for the same number of shots.
- **The router hardly notices the difference.** All three kinds of check-up helped it by a similar amount. The gaps between them are small, as the last table shows.
- **Choosing cleverly what to test helped only a little**, and so did starting from old data once testing began.
- **Old data on its own was not a reliable guide.** Its average gain was positive, but the 95% interval includes zero.

The first idea was that clever selection would matter most. The data did not support that, because parallel testing is already so cheap.

## How it works

1. **Real data.** IBM error rates for 9 chips at two dates, 1 to 17 months apart, taken from two versions of the open-source `qiskit-ibm-runtime` package (Apache 2.0). The newer date is the hidden truth.
2. **"Bad"** means an error rate above 3 times the chip's old median.
3. **A test** runs a sequence of CNOTs that should cancel out and checks the answer. The more often it is wrong, the worse the connection.
4. **Batches.** CP-SAT finds the fewest parallel batches, where no two tested connections share a qubit or sit next to each other.
5. **Beliefs.** Each connection has a probability for every possible error rate, updated with Bayes' rule after each test. The starting beliefs are learned from the other chips only.
6. **Measurement errors.** Each qubit is misread with the rate IBM measured for it at the newer date. The check-up does not know these rates. It either ignores them, or estimates them with a reference batch, whose shots count towards the total.
7. **The payoff.** The router plans with what the check-up believes, and the result is simulated with the true error rates.

Run it with `python run_checkup.py` (about 6 minutes on 4 cores). Finding bad connections is repeatable. The router part can differ slightly between runs, because the solver may pick a different one of several equally good answers.

## Run it on a real IBM chip

**This has not been done yet.** The steps below were rehearsed offline and tested against a stand-in for IBM's service, but never against IBM itself.

1. **Rehearse** (about 2 minutes, no account): `python run_on_ibm.py --rehearse`
2. **Make a free account** at [quantum.cloud.ibm.com](https://quantum.cloud.ibm.com) and create an API key there.
3. **Save the key on your computer:** `python run_on_ibm.py --save-account`. It asks for the key without showing it. Qiskit stores it in your home folder, not in this project. Never put it in the code, in a chat or on GitHub, and do not do this on a shared computer.
4. **Send one job:** `python run_on_ibm.py --submit`. It shows the chip and the number of shots, and sends nothing unless you type `yes`. IBM stops the job after 60 seconds of quantum time.
5. **Collect the result** when the job is done: `python run_on_ibm.py --fetch JOB_ID`. The queue can take hours.

By default this is 40 circuits with 25 shots each. The circuits themselves should need less than a second, but IBM adds its own overhead, so check the real use in your account after the first job.

How the real tests differ from the simple simulated ones:

- Every test uses random gates that are undone at the end, so the errors of the chip act more like the random errors in our formula.
- The right answer is a random bit string, so it does not matter if 1 is misread more often than 0.
- The result is compared with the error rates IBM published for the same chip. Those are a comparison, not the truth. We expect our numbers to be a bit higher, because we run neighbouring tests at the same time and the qubits also lose some information while they wait.

## Results

![Bad connections found against shots](../results-checkup/chart_checkup.png)

<!-- checkup:begin (generated, do not edit) -->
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
<!-- checkup:end -->

## Limits, and what comes next

- **The tests are simulated.** They leave out waiting errors and crosstalk, and they assume gate errors are random. Real chips may need more shots.
- **Misreading is assumed to be symmetric**: 0 read as 1 as often as 1 read as 0. On real chips, 1 is usually misread more often.
- **Some qubits cannot be tested.** If a qubit is read wrongly half the time, its measurement is a coin flip and tells us little about its connections.
- **Only the check-up has measurement errors.** The programs in the router test are still simulated with CNOT errors only.
- **The data has two dates per chip.** It cannot show how fast connections go bad from day to day.
- **Only patches with a bad connection were used in the router test**, so the gain there is larger than for a random patch.
- **Next:** the real chip run described above.
- **Not yet done:** a proper literature review. IBM and others already benchmark many connections in parallel, so read that work before claiming anything is new.
