from __future__ import annotations

import math

from emc2.mapper import Mapper, MapperConfig


def test_attack_zero_snaps_on_first_and_later_rise() -> None:
    m = Mapper(cfg=MapperConfig(rms_gain=1.0, dim_attack_s=0.0, dim_release_s=0.04))
    m.feed_audio("/audio/rms", 1.0)
    assert m.rgb_byte(now=1.0) == (255, 255, 255)
    m.feed_audio("/audio/rms", 0.0)
    m.rgb_byte(now=1.001)
    m.feed_audio("/audio/rms", 1.0)
    assert m.rgb_byte(now=1.002) == (255, 255, 255)


def test_release_follows_time_constant() -> None:
    m = Mapper(cfg=MapperConfig(rms_gain=1.0, dim_attack_s=0.0, dim_release_s=0.04))
    m.feed_audio("/audio/rms", 1.0)
    assert m.rgb_byte(now=10.0) == (255, 255, 255)
    m.feed_audio("/audio/rms", 0.0)
    r, g, b = m.rgb_byte(now=10.04)
    # one tau of exponential decay → ~0.368 remaining
    expected = int(math.exp(-1.0) * 255)
    assert r == g == b
    assert abs(r - expected) <= 2


def test_bass_mix_when_present() -> None:
    m = Mapper(cfg=MapperConfig(rms_gain=1.0, dim_attack_s=0.0, dim_release_s=0.0))
    m.feed_audio("/audio/rms", 0.0)
    m.feed_audio("/audio/bass", 1.0)
    r, *_ = m.rgb_byte(now=1.0)
    assert r == int(0.5 * 255)
