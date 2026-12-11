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

**macOS panel:** `apps/Emc2Panel` — Xcode SwiftUI app for listen/audio + gain slider (`/emc2/gain` on `:9201`), **Test flash**, and **Blackout**. The panel does not hard-code fixture maps; it inherits `emc2 listen` / `emc2 audio` CLI defaults.

**Roadmap:** `docs/ROADMAP.md` (OSC-only RGB + intensity). **Rig audio tests:** `docs/audio-routing-tests.md` (Traktor, Maschine, S88 taps).

## Audio → DMX latency (4-PAR chain)

Visible lag while playing/recording — including apparent start-to-end lag along the daisy-chain — is **not** a DMX512 / RS-485 property of the 4-PAR rig, and it does **not** require a USB dongle per light.

DMX512 on RS-485 is a single serial stream at 250 kbit/s (~44 µs per slot). Channels 1–28 (the whole 4-PAR map at addresses 1 / 8 / 15 / 22) take on the order of **~1 ms** from the first slot to the last. The ultraDMX MAX already refreshes that universe; extra USB hops would not fix perceived lag.

### What made the chain sluggish

Before the latency fix, four software issues stacked:

1. **Two smoothing stages.** `audio_osc.py` applied an attack/release envelope, then `mapper.py` applied another (`dim_attack` / `dim_release`). Attack time added up.
2. **Large audio block.** `emc2 audio --block-ms` defaulted to **46 ms** (`audio_osc` itself defaulted to **80 ms** if invoked directly). That was a floor on how soon a transient could appear on OSC.
3. **30 Hz sleep-after-send.** `engine.py` called `send_universe()` then `time.sleep(1/30)`. The real period was *work + 33 ms*, so refresh fell below 30 Hz whenever USB I/O took time.
4. **Full 512-channel Enttec frames** every tick, even though the plan only uses ~24–28 slots. A 512-slot frame is ~23 ms on the DMX wire vs ~1 ms for a 24-slot frame.
5. **Overlapping fixture addresses.** `emc2 listen` defaulted to `schemas/fixtures/par_chain_1234.json`, four **3-channel** RGB PARs at start addresses **1, 2, 3, 4**. `fill_universe()` overwrote channels 2–4. The physical Czgors are addressed **1, 8, 15, 22**.

None of that is daisy-chain physics. A 120 Ω terminator on the last PAR OUT is still required for a clean RS-485 line; it is not a latency control.

`main` now uses the defaults in the timing table above (landed from [PR #1](https://github.com/ixamal/emc2/pull/1)). Audio is the only smoothing stage. The DMX loop deadline-paces at ~40 Hz. Frames trim to used channels (Enttec minimum **24**). `emc2 blackout` still sends a **512-slot** all-zero universe so stray high channels go dark. OSC / gain stay on **`127.0.0.1`** (`:9200` / `:9201`).

### Hardware checklist (4× Czgor 36-LED RGB PAR)

Show Mac `ix`, DMXking ultraDMX MAX over USB (`/dev/cu.usbmodem…`), 3-pin daisy-chain:

1. All four fixtures in the **same** channel mode (3ch → `par4_rgb.json`; 7ch → `par_chain_7ch.json`).
2. Addresses **d001 / d008 / d015 / d022**.
3. **120 Ω terminator** on the last PAR DMX OUT.
4. If the head ignores ch 1, the dongle can still pass DMX downstream — confirm **DMX mode** and **d001**, or `emc2 probe --address 2`. If it never tracks, **dongle → second PAR IN** and drop the head from the map (through-hole only).

### Run it

```bash
cd ~/github/ixamal/emc2
.venv/bin/python -m pytest -q
.venv/bin/emc2 listen --device /dev/cu.usbmodem…   # default: par4_rgb.json
.venv/bin/emc2 audio --no-flash                    # 12 ms block; raise --block-ms toward 46 if hats flutter
```

Hats flutter: `emc2 audio --block-ms 46`. Full 512-ch frames: `emc2 listen --dmx-size 512`. Old overlapping bench map: `emc2 listen --fixtures schemas/fixtures/par_chain_1234.json` (warns). `emc2 blackout` still zeros the universe.

## License

Apache-2.0 (Alkalurops open core).
