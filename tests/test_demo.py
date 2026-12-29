import sys

import pytest

import demo


def run(monkeypatch, *args):
    monkeypatch.setattr(sys, "argv", ["demo.py", *args])
    demo.main()


def test_demo_shows_every_router(monkeypatch, capsys):
    run(monkeypatch, "--circuit", "ghz", "--qubits", "4", "--chip", "line", "--size", "5")
    text = capsys.readouterr().out
    for word in ("Greedy", "SABRE", "Fewest SWAPs", "Noise-aware", "placement", "simulated fidelity"):
        assert word in text


def test_demo_reads_a_qasm_file(monkeypatch, capsys, tmp_path):
    f = tmp_path / "c.qasm"
    f.write_text('OPENQASM 2.0;\ninclude "qelib1.inc";\nqreg q[3];\ncreg c[3];\n'
                 "h q[0];\nccx q[0],q[1],q[2];\nmeasure q -> c;\n", encoding="utf-8")
    run(monkeypatch, "--qasm", str(f), "--chip", "ring", "--size", "5")
    assert "3 qubits, 6 CNOTs" in capsys.readouterr().out


def test_demo_explains_bad_input(monkeypatch, capsys):
    with pytest.raises(SystemExit):
        run(monkeypatch, "--chip", "grid", "--size", "7")
    assert "grid needs" in capsys.readouterr().err
