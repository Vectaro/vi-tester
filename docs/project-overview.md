# V-I tester — project overview

[Українською](uk/project-overview.md)

Development reference: where the project stands, open issues, check voltages.

## What it is
A DIY V-I tester (analog signature analyzer, Huntron Tracker style) on an ESP32. It drives a sine into a point on an unpowered board through Rs, measures the voltage at the point and the current, and draws the curve. Reference from a good board → comparison with a dead one. Goal: open source on GitHub, a PC add-on that loads boardview files (OpenBoardView fork) and a database of reference signatures.

## Status (7 Dec 2026)
- Firmware draft 3 is flashed (6 Dec), protocol R/A/F/C/P/?, measures correctly. Full report: [`TESTS-2026-12-06.md`](TESTS-2026-12-06.md).
- Verified on the board: commands, ADC zero, clean amplitudes at A16/A32/A64, 50/100 Hz without overruns (limit ~108 Hz), all three relays switch, resistors read correctly on their ranges (1k → 981/978 Ω, 100k → 99.6/100.7 kΩ).
- Relays rewired: module VCC is now on the ESP32 3V3 (on 5 V they would not release). Control is active-low (P0, `RELAY_ACTIVE_LOW 1`).
- **PC software:** OpenBoardView fork with a V-I tester panel. On 7 Dec it had its first run on a real laptop board (LCFC NM-D471, 292 nets × 3 ranges): hardware and calibration work, repeatability ~1 %. The report had many false alarms (CPU straps tied to ground, RCOMP, probe points under BGA); the classifier is being tuned.

## Open issues (from the 6 Dec tests) and what to do
1. **Zero of B is ~0.54 V above A (1835 vs 1295 mV).** Scaler zero = Vref·1.1, so Vref B ≈ 1.67 V instead of 1.18 V. That is almost exactly a 10k/10k divider from 3V3 (1.65 · 1.1 = 1.82 V). Most likely the Vref B divider (R14 in the Proteus schematic) has a 10k instead of an 18k. Check: measure pin 5 of U2 (should be ≈ 1.18 V) and R14. Why it matters: with a 1.835 V zero, at −7.4 V the scaler B output goes to ~2.57 V, above the ADC's linear range (~2.45 V) and into the BAT54S, so the negative half-wave of B is compressed at full amplitude.
2. **Clipping at A127 (node A −6.3…+4.7 V instead of ±7.4).** Asymmetric, the positive side is cut. First measure +12/−12 on pins 8/4 of U1 during an A127 capture and the AC voltage on pin 1 of U1 with a multimeter (an undistorted ±6.9 V sine ≈ 4.9 V RMS). If +12 sags, look for a load or bad contact on +12; if the rails are fine, find where it clips (U1 output or the scaler). Work at A64 for now.
3. **Amplitude ~92 % of the calculated value at A16–A64** (A64 = ±3.45 instead of ±3.73 V): the ESP32 DAC output impedance into R1 10k. Not a problem, VA is measured directly.
4. **3–4 % crosstalk from A to B at R0.** With all relays off, B hangs on the TVS capacitance and R10; open contacts and wires couple a few tens of pF. Does not affect measurements (R0 is not used, and with a relay on Rs dominates).
5. **SRD-05VDC relays at 3.3 V** — below the guaranteed pick-up voltage (75 % of 5 V = 3.75 V). Works now, but marginally. Robust fix: module VCC back on 5 V and IN driven by an NPN (GPIO → 1k → base, emitter to GND, collector to IN). The logic then inverts → P1.

## PC software
What it has to do: load a boardview, say where to put the probe (part / pin / net, ground clip on GND), capture the curve, predict the expected curve from the boardview, compare it with the measured one and list suspicious nets, highlighted on the board.

Limitation: a boardview has parts, pins, nets and coordinates, but mostly no component values and nothing about IC internals (ESD diodes), so the curve can't be computed exactly from scratch. Three-level approach:
1. **Prediction from net topology** — capacitors only → ellipse; an IC pin → diode knee ~0.5–0.7 V; resistor to ground → sloped line; GND → short; nothing → open. A curve of the wrong class is flagged.
2. **Comparing similar nets against each other** — identical channels (DDR, USB pairs, VRM phases, identical ICs) are grouped and outliers are flagged.
3. **Reference database** — a pass over a known-good board of the same model, then direct comparison; the database can be published on GitHub.

Decision (6 Dec 2026): an **OpenBoardView fork** (C++/ImGui, SDL2, CMake, MIT) with a tester panel. The classifier is in C++, thresholds are tuned on real curves. OBV already reads XZZ (.pcb), so no separate parser is needed. User guide: [`pc-program.md`](pc-program.md). The fork's source: [Vectaro/openboardview-vitester](https://github.com/Vectaro/openboardview-vitester), branch `vi-tester`.

## Hardware (as built)
| What | Value |
|---|---|
| MCU | ESP32 DevKit (ESP32-D0WD-V3, 4 MB, CH340) |
| U1 | NE5532: half A — driver, half B — scaler A |
| U2 | TL072: half A — buffer, half B — scaler B |
| Op-amp supply | A0512S-1W, 5 V USB → ±12 V |
| R2 | **45k** (18k+18k+10k+1k), gain ×4.5, ≤ ±7.4 V at the probe |
| Rs (measured) | K1 **970 Ω**, K2 **9.91 kΩ**, K3 **100.0 kΩ** |
| Relays | 3× SRD-05VDC, 1 channel, no optocoupler, VCC from 3V3, Rs on NO, active-low |
| Scalers | 100k/10k, Vref ≈ 1.18 V (18k/10k from 3V3), Vadc = 1.30 − 0.1·V |
| Protection | 2× BAT54S on the ADC inputs, SMBJ12CA between node B and ground |

## ESP32 pins
DAC = GPIO25, ADC A = GPIO34, ADC B = GPIO35, relays K1/K2/K3 = GPIO26/27/32.

## Check voltages (to ground)
| Point | Expected |
|---|---|
| pin 8 / pin 4 of U1, U2 | ≈ +12 / −12 V (up to 13–14 V unloaded) |
| 5V | ≥ 4.5 V |
| pin 5 of U1, U2 (Vref) | ≈ 1.18 V |
| pin 1 of U1 (driver, no signal) | ≈ 0 V |
| pin 7 of U1, U2 (scalers, no signal) | ≈ 1.30 V |
| pin 1 of U2 (buffer) | ≈ 0 V |

## Proteus schematic
The Proteus schematic is electrically identical to [`schematic.svg`](schematic.en.svg). Its designators: Rs = R7/R8/R9, scaler A = R4/R13/R16, buffer/scaler B = R10/R12/R11/R17, Vref = R5/R6/C2 and R14/R15/C5, BAT54S = D1/D2, TVS = D3, A0512S = U4.
