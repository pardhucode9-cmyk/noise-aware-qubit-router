"""Checks for the real-chip run. Nothing here contacts IBM."""

import json
import warnings
from types import SimpleNamespace

import numpy as np
import pytest
from qiskit.quantum_info import Statevector
from qiskit_aer import AerSimulator

import run_on_ibm
from checkup import hardware, model
from qrouter.chips import Chip
from qrouter.simulate import noise_model


@pytest.fixture(scope="module", params=["brisbane", "fez"])
def compiled(request):
    """A small plan for a chip with ECR gates and one with CZ gates."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        from qiskit_ibm_runtime.fake_provider import FakeProviderForBackendV2

        backend = FakeProviderForBackendV2().backend(f"fake_{request.param}")
    chip = next(h for h in model.histories() if h.machine == request.param)
    plan = hardware.make_plan(backend.num_qubits, chip.links, length=4, rounds=2, shots=5)
    return backend, chip, plan, hardware.compile_for(backend, plan.circuits)


def test_perfect_chip_always_gives_the_expected_answer(compiled):
    _, _, plan, ready = compiled
    result = AerSimulator(method="matrix_product_state").run(ready, shots=5).result()
    for i, test in enumerate(plan.tests):
        for text in result.get_counts(i):
            assert [int(b) for b in reversed(text)] == test["expected"]


def test_compiled_circuits_use_only_real_connections_and_the_promised_gates(compiled):
    backend, chip, plan, ready = compiled
    allowed = set(run_on_ibm.links_of(backend))
    for qc, test in zip(ready, plan.tests):
        used = {}
        for item in qc.data:
            if len(item.qubits) == 2 and item.operation.name != "barrier":
                pair = tuple(sorted(qc.find_bit(q).index for q in item.qubits))
                assert pair in allowed and item.operation.name in backend.target.operation_names
                used[pair] = used.get(pair, 0) + 1
        assert used == {chip.links[i]: n for i, n in zip(test["links"], test["cnots"])}
        if test["links"]:
            assert min(test["cnots"]) >= 4 and max(test["cnots"]) <= 4 + 3


def test_every_connection_is_tested_every_round(compiled):
    _, chip, plan, _ = compiled
    tested = sorted(i for t in plan.tests for i in t["links"])
    assert tested == sorted(2 * list(range(len(chip.links))))
    assert sum(not t["links"] for t in plan.tests) == 2  # one reference circuit per round


def test_formula_still_holds_for_the_scrambled_test():
    e = 0.03
    noise = noise_model(Chip("pair", 2, {(0, 1): e}))
    rng = np.random.default_rng(5)
    for _ in range(3):
        qc, cnots, expected = hardware.one_test(12, rng)
        assert Statevector(qc).probabilities()[expected[0] + 2 * expected[1]] == pytest.approx(1)
        qc.save_probabilities(label="p")
        p = AerSimulator(method="density_matrix", noise_model=noise).run(qc, optimization_level=0).result().data(0)["p"]
        assert p[expected[0] + 2 * expected[1]] == pytest.approx(model.survival(e, cnots), abs=1e-6)


def test_counting_right_and_wrong():
    batch = {"links": [7], "expected": [1, 0]}
    assert hardware.count_right(batch, np.array([[1, 0], [1, 1], [1, 0]], bool)) == [2]
    reference = {"links": [], "expected": [1, 0]}
    assert hardware.count_right(reference, np.array([[1, 0], [1, 1], [0, 1]], bool)) == [1, 2]


class FakeIBM:
    """Stands in for IBM's service, so the send and collect steps can be tested offline."""

    def __init__(self, backend, chip, old_records=True):
        self.sent, self.chip, self.old_records = [], chip, old_records
        self.properties, self.real = backend.properties(), backend
        self.name, self.num_qubits, self.target = "ibm_test", backend.num_qubits, backend.target

    def least_busy(self, **_):
        backend = SimpleNamespace(name=self.name, num_qubits=self.num_qubits, target=self.target)
        backend.properties = self._properties
        return backend

    def _properties(self, datetime=None):
        if datetime is not None and not self.old_records:
            raise RuntimeError("not on this plan")
        return self.properties

    def job(self, _):
        return self.sent[0]


@pytest.fixture
def ibm(compiled, monkeypatch, tmp_path):
    backend, chip, _, _ = compiled
    fake = FakeIBM(backend, chip)

    class Sampler:
        def __init__(self, mode):
            self.options = SimpleNamespace(max_execution_time=None)

        def run(self, circuits, shots):
            fake.limit = self.options.max_execution_time
            saved = AerSimulator(method="matrix_product_state").run(circuits, shots=shots, memory=True).result()

            def bits(i):
                return np.array([[c == "1" for c in reversed(m)] for m in saved.get_memory(i)])

            result = [SimpleNamespace(data=SimpleNamespace(c=SimpleNamespace(to_bool_array=lambda order, i=i: bits(i))))
                      for i in range(len(circuits))]
            fake.sent.append(SimpleNamespace(job_id=lambda: "job1", status=lambda: "DONE", usage=lambda: 3,
                                             result=lambda: result))
            return fake.sent[-1]

    import qiskit_ibm_runtime

    monkeypatch.setattr(qiskit_ibm_runtime, "SamplerV2", Sampler)
    monkeypatch.setattr(run_on_ibm, "service", lambda: fake)
    monkeypatch.setattr(run_on_ibm, "test_length", lambda threshold: 3)
    monkeypatch.setattr(run_on_ibm, "compile_for", lambda _, circuits: hardware.compile_for(backend, circuits))
    monkeypatch.setattr(run_on_ibm, "OUT", tmp_path)
    return fake


@pytest.mark.parametrize("answer", ["", "no", "y"])
def test_nothing_is_sent_without_a_yes(ibm, monkeypatch, capsys, answer):
    monkeypatch.setattr("builtins.input", lambda _: answer)
    run_on_ibm.main(["--submit", "--rounds", "1"])
    assert ibm.sent == [] and "Nothing was sent" in capsys.readouterr().out


@pytest.mark.parametrize("old_records", [True, False])
def test_send_then_collect(ibm, monkeypatch, capsys, tmp_path, old_records):
    ibm.old_records = old_records
    monkeypatch.setattr("builtins.input", lambda _: "yes")
    run_on_ibm.main(["--submit", "--rounds", "1", "--max-seconds", "45"])
    assert len(ibm.sent) == 1 and ibm.limit == 45
    run_on_ibm.main(["--fetch", "job1"])
    saved = json.loads((tmp_path / "job1.json").read_text(encoding="utf-8"))
    assert saved["used_old_data"] is old_records and saved["quantum_seconds"] == 3
    # The stand-in chip is perfect, so every test must have come out right.
    assert all(c == 25 for t, cs in zip(saved["tests"], saved["counts"]) if t["links"] for c in cs)
    assert "check-up says bad: 0" in capsys.readouterr().out


def test_reads_ibm_calibration_records(compiled):
    backend, chip, _, _ = compiled
    links, readout = run_on_ibm.errors_from(backend.properties(), chip.links)
    assert np.allclose(links, chip.new, atol=1e-5) and np.allclose(readout, chip.new_readout, atol=1e-4)


def test_one_action_is_required():
    with pytest.raises(SystemExit):
        run_on_ibm.main([])


