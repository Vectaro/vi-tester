# Fallbacks if something doesn't work

[Українською](uk/fallbacks.md)

As built: R2 = 45k (18k+18k+10k+1k, amplitude ≤ ±7.4 V), SMBJ12CA TVS on node B (red probe). Measured Rs: 970 Ω / 9.91 kΩ / 100.0 kΩ.

## 1. Need more amplitude
Keep R2 within 43–48k: the DAC gives up to 3.3 V p-p, the NE5532 on ±12 V guarantees ~±9 V of output swing, and the TL072 input must stay at least 3 V above −12 V (below that, older TL072s reverse phase).
**For more:** replace the TL072 with a TL072H and raise R2 to 51k (~±8.4 V).

## 2. Open probes show an ellipse instead of a flat line on the 100k range
**Cause:** TVS capacitance (SMBJ12CA ~1.2 nF, more for 1.5SMBJ12CA) across the probes. At 100–150 Hz that's ~11–28 % error on 100k, ~1–3 % on 10k, invisible on 1k. It can't be compensated in software (the capacitance is non-linear).
**Fix:** remove the TVS from node B and fit instead:
- 1N4148: anode to B, cathode to +12 V
- 1N4148: anode to −12 V, cathode to B
- move the SMBJ12CA between +12 V and GND (a second one between −12 V and GND)

## 3. Relay won't turn off
5 V low-level-trigger modules may not release from the ESP32's 3.3 V.
**Fix:** a transistor between GPIO and IN, or the H/L jumper on the module. The firmware logic is set by `RELAY_ACTIVE_LOW`.

## 4. OVERRUN in the viewer
The ESP32 can't read both ADC channels fast enough at the current frequency.
**Fix:** lower the frequency (`F60` or less).

## Checked (OK)
- NE5532 load: worst case on 1k with shorted probes ~975 Ω, < 10 mA peak (op-amp short-circuit current is 38 mA typical).
- Probe short-circuit current at ±7.4 V: 1k → 7.6 mA, 10k → 0.75 mA, 100k → 74 µA.
- Power in Rs ≤ 30 mW.
- TVS leakage at working voltage < 1 µA.
