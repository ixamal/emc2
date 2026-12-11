from __future__ import annotations

from pathlib import Path

from emc2.dmx_usb import MAX_DMX_SIZE, MIN_DMX_SIZE, DmxOutput, clamp_dmx_size
from emc2.engine import DEFAULT_DMX_FPS, Emc2Engine, pace_after_work
from emc2.fixtures import DEFAULT_FIXTURES

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "schemas" / "fixtures"


def test_clamp_dmx_size() -> None:
    assert clamp_dmx_size(1) == MIN_DMX_SIZE
    assert clamp_dmx_size(24) == 24
    assert clamp_dmx_size(28) == 28
    assert clamp_dmx_size(512) == 512
    assert clamp_dmx_size(600) == MAX_DMX_SIZE


def test_pace_after_work_sleeps_when_ahead() -> None:
    interval = 0.025
    deadline = 1.0
    sleep_s, nxt = pace_after_work(now=1.010, deadline=deadline, interval=interval)
    assert abs(sleep_s - 0.015) < 1e-9
    assert abs(nxt - 1.025) < 1e-9


def test_pace_after_work_skips_sleep_on_overrun() -> None:
    sleep_s, nxt = pace_after_work(now=1.050, deadline=1.0, interval=0.025)
    assert sleep_s == 0.0
    assert nxt == 1.050


def test_send_universe_uses_trimmed_frame(monkeypatch) -> None:
    rendered: dict = {}

    class FakeDmx:
        def __init__(self, **kwargs) -> None:
            self.dmx_size = kwargs["dmx_size"]
            self.levels: dict[int, int] = {}

        def set_channel(self, channel: int, level: int) -> None:
            self.levels[channel] = level

        def blackout(self) -> None:
            self.levels = {i: 0 for i in range(1, self.dmx_size + 1)}

        def render(self) -> None:
            rendered["size"] = self.dmx_size
            rendered["levels"] = dict(self.levels)

    monkeypatch.setattr("emc2.dmx_usb.DmxPy", FakeDmx)
    out = DmxOutput("/dev/null", dmx_size=24)
    out.send_universe([9, 8, 7])
    assert rendered["size"] == 24
    assert len(rendered["levels"]) == 24
    assert rendered["levels"][1] == 9
    assert rendered["levels"][2] == 8
    assert rendered["levels"][3] == 7
    assert rendered["levels"][24] == 0


def test_engine_uses_plan_frame_size_and_default_fps() -> None:
    engine = Emc2Engine(fixture_path=DEFAULT_FIXTURES, dry_run=True)
    assert engine.dmx_fps == DEFAULT_DMX_FPS == 40.0
    assert engine.dmx.dmx_size == 24
    slots = engine.plan.fill_universe(1, 2, 3)
    assert len(slots) == 24


def test_engine_dmx_size_override() -> None:
    engine = Emc2Engine(fixture_path=DEFAULT_FIXTURES, dry_run=True, dmx_size=32)
    assert engine.dmx.dmx_size == 32


def test_engine_mixed_plan_frame() -> None:
    engine = Emc2Engine(fixture_path=FIXTURES / "par_chain_mixed.json", dry_run=True)
    assert engine.dmx.dmx_size == 24
    assert engine.plan.overlapping_pairs() == ()
