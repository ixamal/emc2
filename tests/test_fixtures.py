from __future__ import annotations

from pathlib import Path

from emc2.dmx_usb import MIN_DMX_SIZE
from emc2.fixtures import load_fixture_plan

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "schemas" / "fixtures"


def test_par4_rgb_no_overlap_and_trimmed_frame() -> None:
    plan = load_fixture_plan(FIXTURES / "par4_rgb.json")
    assert plan.overlapping_pairs() == ()
    assert [fx.dmx_address for fx in plan.fixtures] == [1, 8, 15, 22]
    assert plan.used_channels == 24
    assert plan.dmx_frame_size == 24

    slots = plan.fill_universe(10, 20, 30)
    assert len(slots) == 24
    for base in (0, 7, 14, 21):
        assert slots[base : base + 3] == [10, 20, 30]
    assert slots[3:7] == [0, 0, 0, 0]


def test_par_chain_7ch_no_overlap_frame_28() -> None:
    plan = load_fixture_plan(FIXTURES / "par_chain_7ch.json")
    assert plan.overlapping_pairs() == ()
    assert plan.used_channels == 28  # address 22 + 7 channels - 1
    assert plan.dmx_frame_size == 28
    slots = plan.fill_universe(1, 2, 3)
    assert len(slots) == 28
    for base in (0, 7, 14, 21):
        assert slots[base : base + 7] == [255, 1, 2, 3, 0, 0, 0]


def test_par_chain_1234_overlaps_and_last_write_wins(capsys) -> None:
    plan = load_fixture_plan(FIXTURES / "par_chain_1234.json")
    pairs = plan.overlapping_pairs()
    assert len(pairs) >= 3
    err = capsys.readouterr().err
    assert "overlapping DMX channels" in err
    assert "par_1" in err and "par_2" in err
    assert plan.dmx_frame_size == MIN_DMX_SIZE

    slots = plan.fill_universe(9, 8, 7)
    # last fixture (par_4 at 4) writes RGB onto 4–6; earlier units clobber 2–4.
    assert slots[3:6] == [9, 8, 7]


def test_par1_rgb7_dimmer_and_black() -> None:
    plan = load_fixture_plan(FIXTURES / "par1_rgb7.json")
    assert plan.overlapping_pairs() == ()
    assert plan.fill_universe(4, 5, 6)[:7] == [255, 4, 5, 6, 0, 0, 0]
    assert plan.fill_universe(0, 0, 0)[:7] == [0, 0, 0, 0, 0, 0, 0]
    assert plan.dmx_frame_size == MIN_DMX_SIZE
