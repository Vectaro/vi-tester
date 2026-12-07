#!/usr/bin/env python3
"""
V-I tester live viewer.

    pip install pyserial matplotlib numpy
    python vi_view.py COM5            (Windows)
    python vi_view.py /dev/ttyUSB0    (Linux)

Keys in the plot window:
    1 / 2 / 3   range 1k / 10k / 100k        0   all relays off
    + / -       amplitude x2 / /2
    z           zero calibration (no probes needed, amplitude is set to 0 for a moment)
    o           open-probe calibration (range 1k, probes in the air!)
    r           save the current curve as reference for this range
    x           clear the reference
    p           pause / resume
    q           quit

X axis = voltage at the probe (V), Y axis = current (mA).
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import serial
import matplotlib.pyplot as plt

# ---------------- hardware constants (prototype) ----------------
RS = {1: 970.0, 2: 9_910.0, 3: 100_000.0}   # measured on the prototype
SCALER_GAIN = 10.0        # 100k / 10k: V_node = (Vzero - Vadc) * 10
AMP_STEPS = [16, 32, 64, 127]                 # ~±0.93 / ±1.85 / ±3.7 / ±7.4 V
PERIODS = 8               # periods averaged per frame

CALIB_FILE = Path('calib.json')
REF_FILE = Path('reference.json')


def load_json(path, default):
    try:
        return json.loads(path.read_text())
    except Exception:
        return default


class Tester:
    def __init__(self, port):
        self.ser = serial.Serial(port, 921600, timeout=3)
        time.sleep(1.5)          # ESP32 resets when the port opens
        self.ser.reset_input_buffer()

    def cmd(self, s):
        self.ser.write((s + '\n').encode())
        while True:
            line = self.ser.readline().decode(errors='ignore').strip()
            if line.startswith('#') or not line:
                return

    def capture(self, periods=PERIODS):
        self.ser.write(f'C{periods}\n'.encode())
        a, b = [], []
        overruns = 0
        while True:
            line = self.ser.readline().decode(errors='ignore').strip()
            if not line:
                raise TimeoutError('no frame from the tester')
            if line.startswith('F '):
                overruns = int(line.split()[3])
                continue
            if line == 'E':
                break
            if line.startswith('#'):
                continue
            x, y = line.split()
            a.append(float(x))
            b.append(float(y))
        return np.array(a), np.array(b), overruns


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    t = Tester(sys.argv[1])

    calib = load_json(CALIB_FILE, {'zero_a': None, 'zero_b': None, 'kb': 1.0})
    refs = load_json(REF_FILE, {})
    state = {'range': 2, 'amp_i': 3, 'paused': False, 'quit': False, 'msg': ''}

    t.cmd(f"R{state['range']}")
    t.cmd(f"A{AMP_STEPS[state['amp_i']]}")

    def to_volts(adc_a, adc_b):
        za = calib['zero_a'] if calib['zero_a'] is not None else np.mean(adc_a)
        zb = calib['zero_b'] if calib['zero_b'] is not None else np.mean(adc_b)
        va = (za - adc_a) * SCALER_GAIN / 1000.0
        vb = (zb - adc_b) * SCALER_GAIN / 1000.0 * calib['kb']
        return va, vb

    def zero_cal():
        t.cmd('A0')
        a, b, _ = t.capture(16)
        calib['zero_a'], calib['zero_b'] = float(np.mean(a)), float(np.mean(b))
        t.cmd(f"A{AMP_STEPS[state['amp_i']]}")
        CALIB_FILE.write_text(json.dumps(calib, indent=2))
        state['msg'] = f"zero: A={calib['zero_a']:.1f} mV, B={calib['zero_b']:.1f} mV"

    def open_cal():
        old = state['range']
        t.cmd('R1')
        a, b, _ = t.capture(16)
        calib['kb'] = 1.0
        va, vb = to_volts(a, b)
        calib['kb'] = float(np.dot(va, vb) / np.dot(vb, vb))   # make VB == VA with no current
        t.cmd(f'R{old}')
        CALIB_FILE.write_text(json.dumps(calib, indent=2))
        state['msg'] = f"open: kB={calib['kb']:.4f}"

    plt.ion()
    fig, ax = plt.subplots(figsize=(8, 7))
    cur_line, = ax.plot([], [], '-', lw=2, label='зараз')
    ref_line, = ax.plot([], [], '--', lw=1.5, label='еталон')
    ax.axhline(0, color='gray', lw=0.5)
    ax.axvline(0, color='gray', lw=0.5)
    ax.set_xlabel('V на щупі, В')
    ax.set_ylabel('I, мА')
    ax.grid(True, alpha=0.3)
    ax.legend(loc='upper left')
    title = ax.set_title('')

    def on_key(ev):
        k = ev.key
        if k in ('1', '2', '3', '0'):
            state['range'] = int(k)
            t.cmd(f'R{k}')
        elif k in ('+', '='):
            state['amp_i'] = min(state['amp_i'] + 1, len(AMP_STEPS) - 1)
            t.cmd(f"A{AMP_STEPS[state['amp_i']]}")
        elif k == '-':
            state['amp_i'] = max(state['amp_i'] - 1, 0)
            t.cmd(f"A{AMP_STEPS[state['amp_i']]}")
        elif k == 'z':
            zero_cal()
        elif k == 'o':
            open_cal()
        elif k == 'r' and 'last' in state:
            refs[str(state['range'])] = {'v': state['last'][0].tolist(), 'i': state['last'][1].tolist()}
            REF_FILE.write_text(json.dumps(refs))
            state['msg'] = 'еталон збережено'
        elif k == 'x':
            refs.pop(str(state['range']), None)
            REF_FILE.write_text(json.dumps(refs))
        elif k == 'p':
            state['paused'] = not state['paused']
        elif k == 'q':
            state['quit'] = True

    fig.canvas.mpl_connect('key_press_event', on_key)

    while plt.fignum_exists(fig.number) and not state['quit']:
        if state['paused']:
            plt.pause(0.1)
            continue
        a, b, ovr = t.capture()
        va, vb = to_volts(a, b)
        r = state['range']
        i_ma = (va - vb) / RS[r] * 1000.0 if r in RS else np.zeros_like(va)
        vb_c, i_c = np.append(vb, vb[0]), np.append(i_ma, i_ma[0])
        state['last'] = (vb_c, i_c)
        cur_line.set_data(vb_c, i_c)

        diff = ''
        ref = refs.get(str(r))
        if ref:
            rv, ri = np.array(ref['v']), np.array(ref['i'])
            ref_line.set_data(rv, ri)
            if len(ri) == len(i_c):
                scale = max(np.max(np.abs(ri)), 1e-6)
                d = np.mean(np.abs(i_c - ri)) / scale * 100
                diff = f' | різниця {d:.1f}%'
        else:
            ref_line.set_data([], [])

        vmax = max(np.max(np.abs(va)), 0.5) * 1.1
        imax = (vmax / RS[r] * 1000.0) if r in RS else 1.0
        ax.set_xlim(-vmax, vmax)
        ax.set_ylim(-imax * 1.1, imax * 1.1)
        rs_name = {0: 'вимк', 1: '1k', 2: '10k', 3: '100k'}[r]
        warn = f' | OVERRUN {ovr}' if ovr else ''
        title.set_text(f"Rs={rs_name}  amp={AMP_STEPS[state['amp_i']]}{diff}{warn}\n{state['msg']}")
        fig.canvas.draw_idle()
        plt.pause(0.01)


if __name__ == '__main__':
    main()
