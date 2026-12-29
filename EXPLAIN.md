# How it works, in simple words

Read this next to the code. Each section names the file it explains.

## The problem

**Qubit.** A bit is 0 or 1. A qubit can be in a mix of both, written as two numbers called amplitudes. When you measure it you get 0 or 1, and the squared size of each amplitude is the chance of that result. With n qubits there are 2^n amplitudes, one for each bit string. Amplitudes can be negative or complex, so they can cancel each other. Quantum algorithms use that cancelling to make wrong answers unlikely.

**Gate.** An operation on qubits. A single-qubit gate changes one qubit. A **CNOT** uses two: if the first (the control) is 1, it flips the second (the target). CNOTs are what link qubits together. Single-qubit gates and CNOTs are enough to build any circuit, so every circuit here is first rewritten into just those two kinds.

**Logical and physical qubits.** The circuit talks about logical qubits q0, q1, q2. The chip has physical qubits 0, 1, 2. The **placement** says which logical qubit sits on which physical one.

**The connection problem.** On many chips a CNOT only works between two physical qubits that are connected. If the circuit wants a CNOT between qubits that are far apart, something has to move.

**SWAP.** Exchanges the states of two connected qubits, so it moves logical qubits around. A SWAP is built from three CNOTs, so it is expensive.

**Routing.** Choose a starting placement and insert SWAPs so that every CNOT lands on a real connection, without changing what the circuit computes.

**Noise.** Each CNOT has a chance of going wrong, and here every connection has its own error rate, from 0.5% to 5%. That is what makes the question interesting: three CNOTs at 0.5% cost less than one CNOT at 5%, so an extra SWAP on good connections can beat a short route over a bad one.

## The pieces

### Chips (`qrouter/chips.py`)
A chip is a graph with an error rate on each edge. Rates are drawn evenly between 0.5% and 5% from a seed, so the same seed always gives the same chip. `symmetries()` lists the ways to flip or turn a chip onto itself, which is used later to shrink the solver's work.

### Circuits (`qrouter/circuits.py`)
- **GHZ**: one Hadamard and a chain of CNOTs. A perfect run gives all zeros half the time and all ones the other half. The chain fits along a path in any of our chips, so zero SWAPs are needed. It tests placement alone.
- **QFT**: the quantum Fourier transform. Run on all zeros, its output is spread evenly over every bit string, and noise also pushes towards an even spread, so damage would not show. Instead we prepare the Fourier state of a number and run the *inverse* QFT. A perfect run gives that number every time, so any damage is visible. Every qubit interacts with every other one, so it needs a lot of routing.
- **Random**: CNOTs between random pairs with random single-qubit gates between them.

### Greedy router (`qrouter/greedy.py`)
Logical qubit i starts on physical qubit i. Go through the gates in order. If the two qubits of a CNOT are not neighbours, SWAP one along the shortest path until they are. It never looks ahead and never looks at error rates. It is the "what if we did nothing clever" baseline.

### Checker (`qrouter/checker.py`)
Every router's output must pass three checks:
1. Every two-qubit gate is on a real connection.
2. The gates are the original ones plus SWAPs, nothing else.
3. The effect is the same. Any circuit is a matrix. We compute the matrix of the original and of the routed circuit, line up the qubits using the start and end positions, and compare. This covers every possible input, including superpositions.

The tests also break circuits on purpose (drop a gate, flip a CNOT, lie about the end positions) and make sure the checker notices.

### The CP-SAT model (`qrouter/cpsat.py`)
If you have done scheduling with CP-SAT, this is a similar idea. Time is cut into **blocks**:

```
block 0 | SWAP layer | block 1 | SWAP layer | block 2 ...
```

Nobody moves inside a block. Between blocks there is one layer of SWAPs that do not share a qubit. All variables are yes/no:

| Variable | Meaning |
|---|---|
| `at[q][p][t]` | logical qubit q is on physical qubit p in block t |
| `swap[e][t]` | connection e is swapped after block t |
| `run[g][e][t]` | CNOT group g runs on connection e in block t |

The rules:
- Each logical qubit is in exactly one place, and each place holds at most one.
- SWAPs in the same layer do not share a qubit.
- A qubit moves if a SWAP touches it, and stays put otherwise.
- Each CNOT group runs exactly once, on a connection that holds both its qubits.
- Two groups that share a logical qubit keep their order. They may be in the same block.

**Fewest SWAPs** minimizes the number of `swap` variables that are on.

**Noise-aware** uses the same variables and rules with a different goal. The chance that no CNOT fails is the product of (1 - error) over all CNOTs. CP-SAT cannot multiply hundreds of numbers, but the log of a product is a sum of logs, and a bigger log means a bigger product. So each connection gets the cost -log(1 - error), multiplied by 1,000,000 and rounded because CP-SAT wants whole numbers. A gate pays the cost once, a SWAP pays it three times, and the solver minimizes the total.

How the model is kept small:
- SWAP variables exist only for real connections.
- CNOTs in a row on the same pair are grouped, because splitting them never helps.
- Empty SWAP layers are pushed to the end, so the same answer is not searched many times.
- For fewest SWAPs, flipping the chip gives an equally good answer, so qubit 0 only tries one place from each set of equivalent places. This is **not** used for noise-aware, because the mirror image of a good connection may be a bad one.
- The greedy answer is given as a starting hint. If it needs more SWAP layers than the model has, only the part that fits is given.

**What "optimal" means here.** Best among circuits that keep the order of gates sharing a qubit, only add SWAPs, and use at most 6 SWAP layers. Real compilers may also cancel or reorder gates, and that is outside this model. Often a stronger claim holds. Each SWAP needs at most one layer of its own, so an answer with k SWAPs always fits in k layers. If every answer that could beat ours has 6 SWAPs or fewer, the model already looked at it, and ours is the best for any number of layers. The CSV records this as `global_optimal`.

For noise-aware, "optimal" is about the *estimate* (the product), not the simulated fidelity.

**Windowed version.** For bigger circuits the exact model is too slow. `route_windowed` cuts the circuit into windows of 4 CNOT layers and solves them one after another, each starting where the last one ended. A window cannot see what comes next, so it can leave qubits in bad places. It is never labelled optimal.

**How we know the solver model is right.** `tests/brute_force.py` finds the true best cost with Dijkstra's algorithm over every state. It shares no code with the model. On all the small test cases the two agree, for both goals.

### SABRE (`qrouter/sabre.py`)
The heuristic used by Qiskit. It keeps a "front layer" of gates that are ready to run, and picks the SWAP that brings those gates, and some upcoming ones, closest together. To find a good starting placement it runs forwards and then backwards through the circuit a few times, using the end of one pass as the start of the next. We try 20 random starts and keep the one with the fewest SWAPs. Only this one Qiskit step runs, so it cannot improve the gates in ways the other routers are not allowed to. It is not told the error rates.

### Noisy simulation (`qrouter/simulate.py`)
SWAPs are written out as three CNOTs. After each CNOT, with probability equal to that connection's error rate, one of the 15 possible two-qubit Pauli errors (bit flips, phase flips and combinations) hits the pair. This is a **depolarizing error**. Aer's own parameter also counts a sixteenth case that does nothing, so we multiply the error rate by 16/15 to match.

The simulator tracks the full density matrix, which holds the exact chances of every result under noise. So there is no sampling luck.

**Hellinger fidelity** compares two lists of chances: `(sum of sqrt(p_i * q_i))^2`. It is 1 when they are the same and 0 when they never overlap.

**Estimated success and fidelity are different numbers.** The estimate assumes any error ruins the run. In the simulation some errors do no visible harm, so fidelity is usually higher. For random circuits, whose output is already spread out, even a very noisy result still overlaps a lot with the ideal one, so their fidelities are high and close together.

## What we found, chart by chart

The exact numbers are in the [README](README.md#results). In words:

**Chart 1, `chart1_gain.png`.** One dot per case: noise-aware fidelity minus fewest-SWAPs fidelity. Right of zero means noise-aware did better. Most dots are on the right, and QFT cases spread furthest. The few dots on the left among small cases are real: the solver found the best *estimate*, but the estimate is not the fidelity, so now and then it picks slightly wrong. On the large cases there are more losses, because the windowed solver cannot look ahead.

**Chart 2, `chart2_routers.png`.** For each setting, the dot is the median fidelity of a router and the line covers the middle half of its cases. Greedy is far behind except on GHZ circuits, where the starting placement already fits on a line or ring. The lines overlap a lot between the other routers, because some chips are simply better than others. That is why chart 1 compares case by case.

**Chart 3, `chart3_time.png`.** Routing time against mean fidelity. Time is on a log scale, so each step is ten times longer. SABRE gets close to the solvers in a few milliseconds. The noise-aware solver gives the highest average, and takes seconds.

**The answer to the question.** Fewest SWAPs is a good rule but not a complete one. In most of the small cases, the noise-aware answer also used the minimum number of SWAPs. The difference was *which* connections it used. Using extra SWAPs to avoid bad connections paid off only in a small share of cases.

### Then we tried real error rates (`qrouter/ibm_chips.py`, `run_real_chips.py`)

The made-up chips have error rates spread evenly from 0.5% to 5%. Real chips are different: most connections are similar and good, and a few are terrible. We cut random 6-qubit patches out of three real IBM machines and ran the same comparison.

The typical gain almost vanished. When every connection is about equally good, counting SWAPs is enough. But when a patch had one terrible connection, avoiding it helped a lot. So the more careful answer is: **on a real chip, noise-awareness is mostly about not using the few bad connections.**

One detail to know: IBM reports the "average gate infidelity" r, and our model uses the chance e that an error hits. For two qubits, e = 5/4 x r. The difference is there because even a random error sometimes leaves the state looking right.

## 15 questions an interviewer might ask

**1. What does this project do?**
It takes a small quantum circuit and a chip where only some qubits are connected, and works out where to put the qubits and which SWAPs to add. It compares four ways of doing that, and measures how close each result is to the right answer under simulated noise.

**2. Why can't you just run the CNOT between any two qubits?**
On many chips a two-qubit gate needs a physical link, and each qubit is linked to only a few others. So the states have to be moved next to each other first.

**3. Why is a SWAP three CNOTs?**
CNOT(a,b), CNOT(b,a), CNOT(a,b) is the same trick as swapping two variables with XOR. First b becomes a XOR b, then a becomes the old b, then b becomes the old a. It also works on superpositions, because gates are linear.

**4. Why logs?**
We want to maximize a product of success chances, and CP-SAT handles sums. Log turns the product into a sum and keeps the order: a bigger product has a bigger log.

**5. Does rounding the logs matter?**
Each cost is kept to 6 decimals, so each gate is off by at most 0.0000005. With 100 gates the log of the estimate is off by at most 0.00005. Two answers closer than that could be ranked wrongly, which does not matter in practice.

**6. When can more SWAPs be better?**
When they are on much better connections. Three CNOTs at 0.5% succeed about 98.5% of the time, and one CNOT at 5% succeeds 95% of the time.

**7. Is the fewest-SWAPs answer unique?**
Usually not. Many answers tie, and the solver returns whichever it finds first, without looking at error rates. A good part of the noise-aware gain is just picking a better answer from among those ties.

**8. What exactly is proven when the solver says OPTIMAL?**
That no better answer exists inside the model: same gate order, only SWAPs added, at most 6 SWAP layers. `global_optimal` adds that more layers would not help. It says nothing about cancelling gates, or about simulated fidelity.

**9. How do you know the routed circuit is still correct?**
The checker compares its full matrix with the original's, after accounting for where qubits start and end. It would not scale to large circuits, because the matrix doubles in each direction with every qubit, but at 9 qubits it takes a fraction of a second.

**10. How do you know the solver model has no bug?**
A separate brute-force search gives the same best cost on all the small test cases, for both goals. And no other router beats an answer that was proven best, across the whole experiment. A test checks that.

**11. Why not use symmetry in the noise-aware model?**
Symmetry says "the mirrored answer is just as good". That is true when counting SWAPs. It is false when the mirrored connection has a different error rate.

**12. Why compare on the same cases, and not just compare averages?**
Chips differ a lot. Some are good and some are bad, and that spread can hide the difference between routers. Taking the difference on each case removes it. Then we report wins, ties, losses and the spread of the differences.

**13. Why simulate if you already have an estimate?**
The solver optimizes the estimate, so judging it by the estimate would be marking its own homework. The simulation measures the output itself. The noise is still our own model, though, with the same error rates the router was given, so it is not proof about real hardware. Even the test on real IBM error rates is a simulation.

**14. What is missing compared to real hardware?**
Single-qubit gate errors, measurement errors, qubits decaying while they wait, gates disturbing their neighbours, and error rates that drift after calibration. Waiting errors matter most here: extra SWAPs make a circuit longer, and this model only charges for their CNOTs. So it may be too kind to answers with more SWAPs.

**15. How would you scale it up?**
The exact model grows with qubits x connections x layers and becomes too slow quickly. Options are the windowed solver, or a heuristic like SABRE with error rates added to its distance measure. Noise-aware mapping is a known research area, and the README links papers on it. Nothing here is a new method.
