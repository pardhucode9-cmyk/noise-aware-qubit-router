from pathlib import Path

import pytest

from qrouter.chips import Chip, load_chip, make_chip, save_chip

ALL = [(l, n) for l in ("line", "ring") for n in range(5, 10)] + [("grid", n) for n in (6, 8, 9)]


@pytest.mark.parametrize("layout,n", ALL)
def test_error_rates_in_range_and_repeatable(layout, n):
    chip = make_chip(layout, n, seed=3)
    assert all(0.005 <= e <= 0.05 for e in chip.errors.values())
    assert chip == make_chip(layout, n, seed=3)
    assert chip.errors != make_chip(layout, n, seed=4).errors


def test_connection_counts():
    assert len(make_chip("line", 7, 0).edges) == 6
    assert len(make_chip("ring", 7, 0).edges) == 7
    assert len(make_chip("grid", 9, 0).edges) == 12


def test_shortest_path():
    assert make_chip("line", 6, 0).shortest_path(1, 4) == [1, 2, 3, 4]
    assert make_chip("ring", 6, 0).shortest_path(0, 4) == [0, 5, 4]
    assert len(make_chip("grid", 9, 0).shortest_path(0, 8)) == 5


def test_symmetry_counts():
    assert len(make_chip("line", 9, 0).symmetries()) == 2
    assert len(make_chip("ring", 9, 0).symmetries()) == 18
    assert len(make_chip("grid", 9, 0).symmetries()) == 8  # rotations and reflections of a square
    assert len(make_chip("grid", 6, 0).symmetries()) == 4


def test_json_round_trip(tmp_path):
    chip = make_chip("grid", 6, 1)
    save_chip(chip, tmp_path / "c.json")
    assert load_chip(tmp_path / "c.json") == chip


def test_example_file_loads():
    assert load_chip(Path(__file__).parent.parent / "examples" / "my_chip.json").error(1, 0) == 0.05


def test_bad_chips_are_refused():
    with pytest.raises(ValueError):
        Chip("x", 3, {(0, 1): 0.01})  # qubit 2 is cut off
    with pytest.raises(ValueError):
        Chip("x", 2, {(0, 1): 1.5})
    with pytest.raises(ValueError):
        make_chip("grid", 7, 0)
    with pytest.raises(ValueError):
        make_chip("line", 4, 0)
