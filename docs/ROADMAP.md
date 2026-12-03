# emc² roadmap

## Next: OSC-only RGB + intensity

**Goal:** Drive fixture color from `/vibe/r`, `/vibe/g`, `/vibe/b` with brightness from a **single** OSC intensity path — without re-blending bass/RMS/onset into the tint channels.

Today `mapper.rgb_byte()` multiplies vibe RGB by audio-derived `dim` (RMS/bass mix + onset + smoothing). That is correct for sound-to-light; it is wrong for manual or replayed moods where color and level should be independently set over OSC.

### Planned behavior

| Mode | Dim source | Tint source |
| --- | --- | --- |
| `sound` (default) | `/audio/*` as today | `/vibe/*` scales tint only |
| `osc` | `/vibe/dim` or `/audio/rms` only (no bass/onset) | `/vibe/r|g|b` |

### Implementation sketch

1. Add `MapperConfig.mode` or env `EMC2_MAPPER_MODE=osc|sound`.
2. In `osc` mode: `dim = smooth(feed from /vibe/dim or /audio/rms)`; `rgb = r,g,b * dim * confidence` (no bass/onset).
3. Panel: RGB sliders + master intensity slider → same `:9200` bus as `listen`.
4. CLI: `emc2 set /vibe/dim 0.5` (or document reuse of `/audio/rms` for tests).

### Out of scope (still)

- FACS / ARKit combo library replay
- Non–loopback OSC

## Done recently

- `emc2 blackout` + Emc2Panel **Blackout** (stop orphans, zero universe, quit hook)