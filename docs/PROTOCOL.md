# ESP32 ↔ PC serial protocol

[Українською](uk/PROTOCOL.md)

USB serial (CH340 / CP210x), **921600 baud**, 8N1. Commands are text lines terminated by `\n` (or `\r`). The command letter is case-insensitive.

The firmware only generates the sine, switches relays and measures. It sends **raw ADC millivolts**. Conversion to volts, calibration and the current `I = (VA − VB) / Rs` are done on the PC.

## Commands

| Command | What it does | Reply |
|---|---|---|
| `R0` … `R3` | range: `R0` all relays off, `R1`/`R2`/`R3` = K1/K2/K3 (Rs ≈ 1k / 10k / 100k). Only one relay is on at a time; 50 ms settle after switching | `#OK R<n>` |
| `A0` … `A127` | sine amplitude in DAC codes. `A127` ≈ 3.3 V p-p at the DAC ≈ ±7.4 V at the probe; `A0` holds the DAC at mid-scale (for zero calibration) | `#OK A<n>` |
| `F10` … `F1000` | frequency, Hz. The real ADC limit is ≈ 108 Hz (see `?`) | `#OK F<n>` |
| `C<n>` | capture one frame averaged over `n` periods (1…64) | frame (see below) |
| `P0` / `P1` / `P2` | relay drive mode: `P0` active-low (off = 3.3 V), `P1` active-high, `P2` active-low with off = pin floating | `#OK P<n>` |
| `?` | status | `# R<n> A<n> F<n> fmax=<Hz> P<n>` |

Errors: `#ERR R`, `#ERR A`, `#ERR F`, `#ERR P`, `#ERR unknown`. After boot the firmware prints `# V-I tester ready`.

Every reply except a frame is a single line starting with `#`.

## Frame (`C<n>`)

```
F <points> <periods> <overruns> <freq_hz>
<a_mV> <b_mV>      ← 64 lines, one per sine step
...
E
```

- `points` is always 64 (DAC steps per period).
- `overruns` — how many steps the ADC could not keep up with. If > 0, lower the frequency.
- `freq_hz` — the actual measured frequency.
- `a_mV`, `b_mV` — per-phase average over the periods. At every step the firmware reads A, B, A, so A is interpolated to the moment B was read.

Before recording, the firmware runs 2 warm-up periods (so capacitors on the board settle). Between frames the DAC rests at mid-scale (0 V at the probe).

## Conversion on the PC

Scalers: `Vadc = Vref·1.1 − 0.1·V`, the signal is inverted.

```
VA = (zeroA − a_mV) · 10 / 1000          [V]
VB = (zeroB − b_mV) · 10 / 1000 · kB     [V]
I  = (VA − VB) / Rs                       [A]
```

- `zeroA`, `zeroB` — mean mV at `A0` (zero calibration). The channel zeros can differ by hundreds of mV and shift when a relay is on, so calibrate them per range.
- `kB` — gain match of channel B to A: on `R1` with the probes in the air there is no current, so `kB` is chosen to make VB = VA.
- `Rs` — the actual measured range resistors.

Curve: X = VB, Y = I.
