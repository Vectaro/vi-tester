# Firmware notes

[Українською](uk/firmware-notes.md)

Actual values on the built prototype that the firmware and PC software have to account for.

## Driver
- **R2 = 45k** (18k + 18k + 10k + 1k in series, measured 45k), R1 = 10k.
- Driver gain: **×4.5** (inverting, DC blocked by C1).
- The sine is generated from a table with `dacWrite`, 64 points per period; full scale (amplitude 127) ≈ 3.3 V p-p → **±7.4 V** at the probe.
- Amplitude steps in `vi_view.py`: 16 / 32 / 64 / 127 → ±0.93 / ±1.85 / ±3.7 / ±7.4 V.

## Ranges (Rs), measured
- K1 → **970 Ω**, K2 → **9.91 kΩ**, K3 → **100.0 kΩ** (entered in `RS` in `tools/vi_view.py`).
- Only one relay on at a time; wait 20–50 ms after switching (contact bounce).
- Check whether the relay modules switch on 0 or on 1 (`RELAY_ACTIVE_LOW` in the firmware). On the prototype the module VCC is on 3V3 and they are active-low.

## Scalers
- `Vadc = Vref·1.1 − 0.1·V`, Vref ≈ 1.18 V (18k/10k from 3V3) → the signal is inverted.
- In `vi_view.py`: zero calibration (`z`) and open-probe calibration (`o`).
- Current: `I = (VA − VB) / Rs`.

## ESP32 pins (as on the schematic)
- DAC = GPIO25, ADC_A = GPIO34, ADC_B = GPIO35, IN K1/K2/K3 = GPIO26/27/32.
