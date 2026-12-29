"""Step 8: noisy simulation with Qiskit Aer.

After every CNOT, with probability `error`, one of the 15 non-trivial two-qubit Pauli errors
hits the pair, each equally likely. That is a depolarizing error, and its chance of doing
nothing is exactly 1 - error, the same number the noise-aware router multiplies.

The simulation tracks the full density matrix, so the result is exact: there is no
shot-to-shot luck when two routers are compared.
"""

import numpy as np
from qiskit.quantum_info import Statevector, hellinger_fidelity
from qiskit_aer import AerSimulator
from qiskit_aer.noise import NoiseModel, depolarizing_error


def noise_model(chip):
    model = NoiseModel(basis_gates=["u", "cx"])
    for (a, b), error in chip.errors.items():
        # Aer's parameter also counts the 1-in-16 chance that the "error" does nothing,
        # so an error rate e needs the parameter 16/15 * e.
        channel = depolarizing_error(error * 16 / 15, 2)
        model.add_quantum_error(channel, "cx", [a, b])
        model.add_quantum_error(channel, "cx", [b, a])
    return model


def ideal_output(circuit):
    """Exact chance of each result, as an array. Bit q of the index is logical qubit q."""
    return Statevector(circuit).probabilities()


def noisy_output(routed, chip):
    """Same layout as ideal_output: we read each logical qubit from where it ended up."""
    qc = routed.with_cnot_swaps()
    qc.save_probabilities(qubits=routed.final, label="p")
    simulator = AerSimulator(method="density_matrix", noise_model=noise_model(chip))
    result = simulator.run(qc).result()
    if not result.success:
        raise RuntimeError(f"Aer failed: {result.status}")
    return np.clip(result.data(0)["p"], 0, None)


def fidelity(p, q):
    """Hellinger fidelity: 1 = identical outputs, 0 = no overlap."""
    return hellinger_fidelity(dict(enumerate(p)), dict(enumerate(q)))
