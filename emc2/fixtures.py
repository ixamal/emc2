from __future__ import annotations

import json
import sys
from dataclasses import dataclass
from pathlib import Path

from .dmx_usb import MAX_DMX_SIZE, MIN_DMX_SIZE, clamp_dmx_size


DEFAULT_CHANNELS = ("red", "green", "blue")


@dataclass(frozen=True)
class RgbFixture:
    name: str
    dmx_address: int  # 1-based DMX slot
    channels: tuple[str, ...] = DEFAULT_CHANNELS

    @property
    def channel_start(self) -> int:
        return self.dmx_address

    @property
    def channel_end(self) -> int:
        return self.dmx_address + len(self.channels) - 1


@dataclass(frozen=True)
class ChannelOverlap:
    first: RgbFixture
    second: RgbFixture


@dataclass(frozen=True)
class FixturePlan:
    universe_size: int
    fixtures: tuple[RgbFixture, ...]
    source: Path | None = None

    @property
    def used_channels(self) -> int:
        last = 0
        for fx in self.fixtures:
            last = max(last, fx.channel_end)
        return last

    @property
    def dmx_frame_size(self) -> int:
        """Wire size for Enttec Pro / ultraDMX MAX (24–512), trimmed to used slots."""
        used = self.used_channels
        cap = clamp_dmx_size(self.universe_size)
        if used <= 0:
            return min(cap, MIN_DMX_SIZE)
        return clamp_dmx_size(min(max(used, MIN_DMX_SIZE), self.universe_size))

    def overlapping_pairs(self) -> tuple[ChannelOverlap, ...]:
        occupied: list[RgbFixture] = []
        overlaps: list[ChannelOverlap] = []
        for fx in self.fixtures:
            for other in occupied:
                if fx.channel_start <= other.channel_end and other.channel_start <= fx.channel_end:
                    overlaps.append(ChannelOverlap(other, fx))
            occupied.append(fx)
        return tuple(overlaps)

    def fill_universe(self, r: int, g: int, b: int) -> list[int]:
        slots = [0] * self.dmx_frame_size
        for fx in self.fixtures:
            base = fx.dmx_address - 1
            values = {"red": r, "green": g, "blue": b}
            if any(values.values()):
                values["dimmer"] = 255
            for offset, key in enumerate(fx.channels):
                idx = base + offset
                if idx >= len(slots):
                    break
                if key in values:
                    slots[idx] = values[key]
        return slots


def _overlap_warning_lines(plan: FixturePlan, path: Path) -> list[str]:
    pairs = plan.overlapping_pairs()
    if not pairs:
        return []
    lines = [
        f"overlapping DMX channels in {path.name} "
        f"(later fixtures overwrite earlier slots; last-write wins):"
    ]
    for pair in pairs:
        a, b = pair.first, pair.second
        lines.append(
            f"  {a.name} [{a.channel_start}-{a.channel_end}] overlaps "
            f"{b.name} [{b.channel_start}-{b.channel_end}]"
        )
    lines.append(
        "For the 4-PAR chain at d001/d008/d015/d022 use schemas/fixtures/par4_rgb.json "
        "(3ch) or par_chain_7ch.json (7ch)."
    )
    return lines


def load_fixture_plan(path: Path, *, warn: bool = True) -> FixturePlan:
    data = json.loads(path.read_text(encoding="utf-8"))
    fixtures = tuple(
        RgbFixture(
            name=f["name"],
            dmx_address=int(f["dmx_address"]),
            channels=tuple(f.get("channels", DEFAULT_CHANNELS)),
        )
        for f in data["fixtures"]
    )
    plan = FixturePlan(
        universe_size=int(data.get("universe_size", MAX_DMX_SIZE)),
        fixtures=fixtures,
        source=path,
    )
    if warn:
        for line in _overlap_warning_lines(plan, path):
            print(f"emc2: {line}", file=sys.stderr)
    return plan


DEFAULT_FIXTURES = Path(__file__).resolve().parent.parent / "schemas" / "fixtures" / "par4_rgb.json"
