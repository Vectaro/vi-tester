# PC software — OpenBoardView + V-I tester

[Українською](uk/pc-program.md)

A fork of [OpenBoardView](https://github.com/OpenBoardView/OpenBoardView) (MIT) with a V-I tester panel: open a boardview, the software walks you through the nets, tells you where to put the probe, captures curves on all three ranges and builds a report. The Windows .exe is in [Releases](https://github.com/Vectaro/vi-tester/releases). The fork's source: [Vectaro/openboardview-vitester](https://github.com/Vectaro/openboardview-vitester), branch `vi-tester`.

![The PC software](software-screen.jpg)

*The tester panel in the PC software: it picks the next point from the boardview, shows where to put the probe and classifies the live curve (here a keyboard-matrix line with a diode-like IC pin).*

## Running it

- Unzip and run `openboardview-vitester.exe`. No installer, the exe is static.
- The exe is not signed yet, so Windows **Smart App Control** blocks it. Either turn SAC off or wait for a signed build (planned via the SignPath Foundation).
- The tester connects over USB; firmware: [`firmware/vi_tester/vi_tester.ino`](../firmware/vi_tester/vi_tester.ino), protocol: [`PROTOCOL.md`](PROTOCOL.md).

## Boardview formats

Everything OpenBoardView reads: BRD, BRD2, BDV, BV*, FZ (with key), CAD, ASC, CST, GenCAD, Allegro BRD, XZZ .pcb. The fork adds **TVW** (Teboview / Tebo-ICT, ported from eagleview, MIT), including component values from the BOM.

## How to use it

The **V-I tester** panel is docked on the right, with three steps at the top:

1. **Tester** — "Auto-detect port" (finds an ESP32 that answers `?`), a specific COM port, or "Simulator". The last working port is remembered.
2. **Calibration** — probes in the air → "Start". Zero on each range separately plus channel B gain match, ~2 s.
3. **Measurements** — the software picks a net and a probe point (test pad → passive pin → the rest; never a point under a BGA), centres it on the board and draws a "PROBE <net>" marker. The black ground clip goes on the board's GND.

Keys: **Enter** — record all three ranges (~1 s) and move to the next net, **PgDn / PgUp** — next / previous, **F2** — show / hide the panel. Clicking a pin on the board measures that net. **Hands-free** mode records by itself once the curve is stable for 3 frames after the probe was lifted.

Auto range picks the Rs that suits the impedance on the probe (open → 100k, short / big capacitors → 1k). Plot: yellow — live, green — recorded, blue — reference.

UI in English and Ukrainian (View → Language), dark and light themes. Noise reduction (Settings → Measurement): Savitzky–Golay smoothing along the period plus averaging of live frames.

## What to check

The "What to check" button:
- **Whole board** — the default.
- **Board blocks** — CPU, RAM, GPU, VRAM, power, charger, USB, display, audio, storage, network, EC. Detected from net names; unnamed nets inherit the block of a neighbouring chip or passive.
- **Around a part** — all nets of a part (UC1, U22…), optionally plus nearby passives.
- **Rectangle** — draw an area with the mouse.

The walk, progress and report stay within the selected area.

## Report

Without a reference, the software predicts what each curve should look like from the net topology and component values:
- IC pin → diode knee; capacitors → ellipse; resistor to GND → sloped line; power rail → may look like a short; < 10 nF → open is acceptable;
- BOM values: total capacitance on a node (tolerance 0.4–2.5×), resistor to GND (0.5–2×);
- **similar nets against each other** (DQ0…DQ7, halves of differential pairs, identical parts): ≥ 12 % from the group median — suspect. If several similar nets measure the same, that is treated as the design, not a fault.

With a reference ("This board is GOOD: make it the reference"), every following board of the same model is compared against it: ≥ 10 % — suspect, ≥ 25 % — fault.

Verdicts: FAULT, SUSPECT, note. The thresholds have only been tuned on one real board so far, so false alarms are possible; check anything suspicious with a multimeter.

## Session files

- `<board>.vitest` — curves of the current board, saved after every record.
- `<board>.good.vitest` — reference from a known-good board.
- Text format (`VITEST 2`): for each net and range a line `M <net> <part.pin> <range> <amplitude> <frequency> <time>` followed by 64-point `V`, `I`, `A` rows.

## Versions

| Version | Date | What's new |
|---|---|---|
| 1 | 6 Dec 2026 | Tester panel: ESP32 link, simulator, net walk, live plot, prediction, classifier, report, reference board |
| 2 | 6 Dec 2026 | TVW reader, BOM values in the report |
| 3 | 6 Dec 2026 | Zero calibration per range (the plot no longer jumps when a relay switches), auto range, all three ranges per Enter, hands-free mode |
| 4 | 6 Dec 2026 | Full UA/EN translation, dark and light themes, F2, noise reduction |
| 5 | 6 Dec 2026 | Area selection: board blocks, around a part, rectangle |
| 6 | 7 Dec 2026 | Fixes after the first real board (LCFC NM-D471, 292 nets): no probe points under BGA, BGA-to-BGA nets skipped, identically measured similar nets treated as by design, a short on a big chip's pin is a suspect with an explanation (straps, RCOMP, SKTOCC), a "re-probe" hint after recording an open |

Open questions: a separate "low resistance" class for 20–150 Ω, wider net-name dictionaries for Apple / Quanta / Wistron / Clevo / AMD boards, probe points on vias (TVW doesn't provide them), a signed exe.
