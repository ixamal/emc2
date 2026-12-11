# emc²

Local sound-to-light for the show Mac: master audio drives PAR brightness; mood tinting comes later. [ixamal](https://github.com/ixamal) · [alkalurops.org](https://www.alkalurops.org)

## Stack

```text
BlackHole (master tap) → audio_osc → /audio/*  on 127.0.0.1:9200
OSC mapper (brightness + optional tint) → USB DMX → RGB fixtures
/vibe/* reserved for combo library replay — not wired in v0.1
```

ix (`127.0.0.1:9000`) and Unreal stay separate. emc² owns **`127.0.0.1:9200`**.

## For performers

1. Route deck **master** into BlackHole (2ch or 16ch tap — one path only; snapshot Audio MIDI Setup first).
2. Start the mapper: `emc2 listen` (add `--device` when the USB DMX interface is connected).
3. Start the analyzer: `emc2 audio` (requires `pip install -e ".[audio]"`).
4. Smoke test without music: `emc2 solid red` or `emc2 ping --rms 0.8`.

FACS / ARKit capture is **out of scope** until the audio → DMX loop is boringly reliable.

## For developers

| Module | Role |
| --- | --- |
| `audio_osc` | Capture → publish `/audio/rms`, `/audio/bass`, `/audio/onset` |
| `mapper` | `/audio/*` + optional `/vibe/*` → per-fixture RGB |
| `dmx_usb` | Serial Open DMX–style frames to Enttec / DMXKing USB |
| `engine` | UDP listener + ~40 Hz deadline-paced DMX refresh |

### Audio → DMX timing (defaults)

| Stage | Default | Flags |
| --- | --- | --- |
| Audio block | **12 ms** | `emc2 audio --block-ms` (raise toward 46 if hats flutter) |
| Audio envelope | attack **0.65** / release **0.22** per block | `--attack` `--release` |
| Mapper dim | attack **0 ms** (snap) / release **40 ms** | `emc2 listen --dim-attack-ms` `--dim-release-ms` |
| DMX refresh | **40 Hz** deadline-paced | `--dmx-fps` |
| Enttec frame | trimmed to used channels, min **24** | `--dmx-size` (24–512) |

Audio is the smoothing stage; the mapper does not add a second slow attack. OSC stays on **`127.0.0.1:9200`** (gain on `:9201`).

### Fixture schemas (`schemas/fixtures/`)

| File | Layout |
| --- | --- |
| **`par4_rgb.json`** | **Default** for `listen` / `solid`. Four 3ch RGB PARs at **1, 8, 15, 22**. |
| `par_chain_7ch.json` | Same addresses, 7ch (dimmer+RGB; strobe/function held at 0). |
| `par_chain_mixed.json` | Head 7ch at 1, downstream 3ch at 8/15/22. |
| `par1_rgb7.json` | Single 7ch at 1 (`emc2 solid` smoke). |
| `par_chain_seq.json` | Bench: skip ch 1, drive 2–4. |
| `par_chain_1234.json` | Bench only — 3ch at start addresses 1–4 **overlap**; `emc2` warns. |

Overlapping start addresses on multi-channel fixtures overwrite slots in `fill_universe()` (last-write wins). `emc2 listen` prints a warning; pick a non-overlapping schema instead of stacking PARs on 1, 2, 3, 4.

**4-PAR show chain:** set every Czgor to the **same** channel mode, addresses **d001 / d008 / d015 / d022**, 3-pin daisy-chain, **120 Ω terminator** on the last PAR DMX OUT. If the head ignores ch 1, the dongle can still pass DMX downstream — confirm **DMX mode** and **d001**, or `emc2 probe --address 2`. If it never tracks, **dongle → second PAR IN** and drop the head from the map (through-hole only).

**Security:** bind OSC and control HTTP to `127.0.0.1` only.

**macOS panel:** `apps/Emc2Panel` — Xcode SwiftUI app for listen/audio + gain slider (`/emc2/gain` on `:9201`), **Test flash**, and **Blackout**.

**Roadmap:** `docs/ROADMAP.md` (OSC-only RGB + intensity). **Rig audio tests:** `docs/audio-routing-tests.md` (Traktor, Maschine, S88 taps).

## License

Apache-2.0 (Alkalurops open core).