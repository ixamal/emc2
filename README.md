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
| `engine` | UDP listener + DMX refresh |

**Security:** bind OSC and control HTTP to `127.0.0.1` only.

**macOS panel:** `apps/Emc2Panel` — Xcode SwiftUI app for listen/audio + gain slider (`/emc2/gain` on `:9201`), **Test flash**, and **Blackout**. The panel does not hard-code fixture maps; it inherits `emc2 listen` / `emc2 audio` CLI defaults.

**Roadmap:** `docs/ROADMAP.md` (OSC-only RGB + intensity). **Rig audio tests:** `docs/audio-routing-tests.md` (Traktor, Maschine, S88 taps).

## Audio → DMX latency (4-PAR chain)

Visible lag while playing/recording — including apparent start-to-end lag along the daisy-chain — is **not** a DMX512 / RS-485 property of the 4-PAR rig, and it does **not** require a USB dongle per light.

DMX512 on RS-485 is a single serial stream at 250 kbit/s (~44 µs per slot). Channels 1–28 (the whole 4-PAR map at addresses 1 / 8 / 15 / 22) take on the order of **~1 ms** from the first slot to the last. The ultraDMX MAX already refreshes that universe; extra USB hops would not fix perceived lag.

### What actually made the chain sluggish / uneven

On `main` today, four software issues stack:

1. **Two smoothing stages.** `audio_osc.py` already applies an attack/release envelope, then `mapper.py` applies another (`dim_attack` / `dim_release`). Attack time adds up.
2. **Large audio block.** `emc2 audio --block-ms` defaults to **46 ms** (`audio_osc` itself defaults to **80 ms** if invoked directly). That is a floor on how soon a transient can appear on OSC.
3. **30 Hz sleep-after-send.** `engine.py` calls `send_universe()` then `time.sleep(1/30)`. The real period is *work + 33 ms*, so refresh falls below 30 Hz whenever USB I/O takes time.
4. **Full 512-channel Enttec frames** every tick, even though the plan only uses ~24–28 slots. The widget payload is start-code + 24–512 channels; a 512-slot frame is ~23 ms on the DMX wire vs ~1 ms for a 24-slot frame. Enttec Pro / ultraDMX MAX also refresh faster on a short universe (widget ceiling ~40 Hz, ~44 Hz at “fastest” on 512, higher when trimmed).
5. **Overlapping fixture addresses.** `emc2 listen` defaults to `schemas/fixtures/par_chain_1234.json`, which places four **3-channel** RGB PARs at start addresses **1, 2, 3, 4**. `fill_universe()` then overwrites channels 2–4 (last-write wins). That looks like uneven or “late” response down the chain. The physical Czgors are addressed **1, 8, 15, 22**.

None of that is daisy-chain physics. A 120 Ω terminator on the last PAR OUT is still required for a clean RS-485 line; it is not a latency control.

### Latency patch — PR [#1](https://github.com/ixamal/emc2/pull/1) (`cursor/audio-dmx-latency-a05b`)

The patch is **not merged yet**. Checkout the branch to run it (see below). Defaults after the patch:

| Stage | Default | Flags |
| --- | --- | --- |
| Audio block | **12 ms** | `emc2 audio --block-ms` — raise toward **46** if high-hats look jittery |
| Audio envelope | attack **0.65** / release **0.22** per block | `--attack` `--release` |
| Mapper dim | attack **0 ms** (snap) / release **40 ms** | `emc2 listen --dim-attack-ms` `--dim-release-ms` |
| DMX refresh | **40 Hz**, deadline-paced | `--dmx-fps` |
| Enttec frame | trimmed to used channels, min **24** | `--dmx-size` (24–512) |

Details:

- Audio is the **only** smoothing stage. Mapper dim **snaps on attack** (0 ms) and uses a 40 ms release so OSC jitter does not zipper the wash.
- The DMX loop **deadline-paces** (~40 Hz): it waits only the remainder of the period after `send_universe()`, and skips sleep on overrun, instead of sleeping 1/30 s *after* each send.
- Frames are trimmed to used channels (Enttec minimum **24**). `emc2 blackout` still sends a **512-slot** all-zero universe so stray high channels go dark.
- OSC / gain stay on **`127.0.0.1`** (`:9200` / `:9201`). Emc2Panel is unchanged and **inherits these CLI defaults** automatically (`emc2 listen --device …`, `emc2 audio --device …`).

### Fixture maps

| File | Layout |
| --- | --- |
| **`par4_rgb.json`** | **PR #1 default** for `listen` / `solid`. Four 3ch RGB PARs at **1, 8, 15, 22**. |
| `par_chain_7ch.json` | Same addresses, 7ch (dimmer+RGB; strobe/function/speed held at 0). |
| `par_chain_mixed.json` | Head 7ch at 1, downstream 3ch at 8/15/22. |
| `par1_rgb7.json` | Single 7ch at 1 (`emc2 solid` smoke). |
| `par_chain_seq.json` | Bench: skip ch 1, drive 2–4. |
| `par_chain_1234.json` | Bench only — 3ch at start addresses 1–4 **overlap**. PR #1 **warns** on stderr; last-write still wins so existing bench commands keep working. |

On current `main`, `emc2 listen` still defaults to `par_chain_1234.json`. After PR #1 it defaults to `par4_rgb.json`. Overlapping start addresses on multi-channel fixtures overwrite slots in `fill_universe()`.

7-channel chain (PR #1):

```bash
emc2 listen --fixtures schemas/fixtures/par_chain_7ch.json --device /dev/cu.usbmodem…
```

### Hardware checklist (4× Czgor 36-LED RGB PAR)

Show Mac `ix`, DMXking ultraDMX MAX over USB (`/dev/cu.usbmodem…`), 3-pin daisy-chain:

1. All four fixtures in the **same** channel mode (3ch → `par4_rgb.json`; 7ch → `par_chain_7ch.json`).
2. Addresses **d001 / d008 / d015 / d022**.
3. **120 Ω terminator** on the last PAR DMX OUT.
4. If the head ignores ch 1, the dongle can still pass DMX downstream — confirm **DMX mode** and **d001**, or `emc2 probe --address 2`. If it never tracks, **dongle → second PAR IN** and drop the head from the map (through-hole only).

### Testing PR #1 locally

Code lives on branch `cursor/audio-dmx-latency-a05b` ([PR #1](https://github.com/ixamal/emc2/pull/1)). `main` is unchanged except for this note.

```bash
cd ~/github/ixamal/emc2
git fetch origin
git checkout cursor/audio-dmx-latency-a05b
.venv/bin/python -m pytest -q          # 16 tests on the PR
.venv/bin/emc2 listen --device /dev/cu.usbmodem…   # default: par4_rgb.json
.venv/bin/emc2 audio --no-flash                    # 12 ms block; raise --block-ms toward 46 if hats flutter
```

Hats flutter: `emc2 audio --block-ms 46`. Full 512-ch frames: `emc2 listen --dmx-size 512`. Old overlapping bench map: `emc2 listen --fixtures schemas/fixtures/par_chain_1234.json` (warns). `emc2 blackout` still zeros the universe.

## License

Apache-2.0 (Alkalurops open core).
