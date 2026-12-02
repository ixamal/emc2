from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


DEFAULT_CHANNELS = ("red", "green", "blue")


@dataclass(frozen=True)
class RgbFixture:
    name: str
    dmx_address: int  # 1-based DMX slot
    channels: tuple[str, ...] = DEFAULT_CHANNELS


@dataclass(frozen=True)
class FixturePlan:
    universe_size: int
    fixtures: tuple[RgbFixture, ...]

    def fill_universe(self, r: int, g: int, b: int) -> list[int]:
        slots = [0] * self.universe_size
        for fx in self.fixtures:
            base = fx.dmx_address - 1
            values = {"red": r, "green": g, "blue": b}
            if any(values.values()):
                values["dimmer"] = 255
            for offset, key in enumerate(fx.channels):
                idx = base + offset
                if idx >= self.universe_size:
                    break
                if key in values:
                    slots[idx] = values[key]
        return slots


def load_fixture_plan(path: Path) -> FixturePlan:
    data = json.loads(path.read_text(encoding="utf-8"))
    fixtures = tuple(
        RgbFixture(
            name=f["name"],
            dmx_address=int(f["dmx_address"]),
            channels=tuple(f.get("channels", DEFAULT_CHANNELS)),
        )
        for f in data["fixtures"]
    )
    return FixturePlan(universe_size=int(data.get("universe_size", 512)), fixtures=fixtures)


DEFAULT_FIXTURES = Path(__file__).resolve().parent.parent / "schemas" / "fixtures" / "par4_rgb.json"