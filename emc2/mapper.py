from __future__ import annotations

import time
from dataclasses import dataclass, field


@dataclass
class AudioState:
    rms: float = 0.0
    bass: float = 0.0
    onset: float = 0.0


@dataclass
class VibeState:
    """Neutral white until combo / FACS replay exists."""

    r: float = 1.0
    g: float = 1.0
    b: float = 1.0
    confidence: float = 1.0


@dataclass
class MapperConfig:
    rms_gain: float = 2.8
    onset_boost: float = 0.08
    onset_decay_s: float = 0.08
    dim_attack: float = 0.32
    dim_release: float = 0.10


@dataclass
class Mapper:
    cfg: MapperConfig = field(default_factory=MapperConfig)
    audio: AudioState = field(default_factory=AudioState)
    vibe: VibeState = field(default_factory=VibeState)
    _onset_until: float = 0.0
    _dim_smooth: float = 0.0

    def feed_audio(self, address: str, value: float) -> None:
        if address.endswith("/rms"):
            self.audio.rms = max(0.0, min(1.0, float(value)))
        elif address.endswith("/bass"):
            self.audio.bass = max(0.0, min(1.0, float(value)))
        elif address.endswith("/onset"):
            if float(value) >= 0.5:
                self._onset_until = time.monotonic() + self.cfg.onset_decay_s

    def feed_vibe(self, address: str, value: float) -> None:
        v = max(0.0, min(1.0, float(value)))
        if address.endswith("/r"):
            self.vibe.r = v
        elif address.endswith("/g"):
            self.vibe.g = v
        elif address.endswith("/b"):
            self.vibe.b = v
        elif address.endswith("/confidence"):
            self.vibe.confidence = v

    def _smooth_dim(self, target: float) -> float:
        alpha = self.cfg.dim_attack if target > self._dim_smooth else self.cfg.dim_release
        self._dim_smooth += alpha * (target - self._dim_smooth)
        return max(0.0, min(1.0, self._dim_smooth))

    def rgb_byte(self) -> tuple[int, int, int]:
        # TODO(docs/ROADMAP.md): osc-only mode — intensity from /vibe/dim or /audio/rms only;
        # do not fold bass/onset into manual RGB.
        now = time.monotonic()
        # HP on the deck → bass near zero; follow RMS so wash still moves.
        if self.audio.bass < 0.04:
            mix = self.audio.rms
        else:
            mix = 0.5 * self.audio.bass + 0.5 * self.audio.rms
        target = max(0.0, min(1.0, mix * self.cfg.rms_gain))
        if now < self._onset_until:
            target = min(1.0, target + self.cfg.onset_boost)
        dim = self._smooth_dim(target)
        conf = max(0.0, min(1.0, self.vibe.confidence))
        r = int(self.vibe.r * conf * dim * 255)
        g = int(self.vibe.g * conf * dim * 255)
        b = int(self.vibe.b * conf * dim * 255)
        return r, g, b