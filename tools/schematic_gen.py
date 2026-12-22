import sys
import schemdraw
import schemdraw.elements as elm

# usage: python schematic_gen.py [en|uk] [out.png|out.svg]
LANG = sys.argv[1] if len(sys.argv) > 1 else 'en'
T = {
    'uk': dict(film='плівка', relay='модуль реле', nc='не підкл.', red='ЧЕРВОНИЙ щуп\n(на точку плати)',
               black='ЧОРНИЙ щуп / крокодил\n(на землю плати)', tvs='TVS SMBJ12CA\n(захист, у нормі\nне проводить)',
               upper='(верхній)', lower='(нижній)', v='В', uF='мкФ', nF='нФ',
               notes='Всі символи землі — одна земля: GND ESP32 = GND/COM A0512S = чорний щуп = GND реле.\n'
                     'U1 і U2 — DIP-8, виводи намальовані у фізичному порядку (вид зверху, ключ біля виводу 1).\n'
                     'Біля кожної мікросхеми: 100нФ + 10мкФ з pin 8 на землю і з pin 4 на землю.\n'
                     'Реле вмикати тільки одне. VCC модулів реле від 3V3, IN активний низьким рівнем.'),
    'en': dict(film='film', relay='relay module', nc='n/c', red='RED probe\n(to test point)',
               black='BLACK probe / clip\n(to board ground)', tvs='TVS SMBJ12CA\n(protection, off in\nnormal operation)',
               upper='(upper)', lower='(lower)', v='V', uF='µF', nF='nF',
               notes='All ground symbols are one ground: ESP32 GND = A0512S GND/COM = black probe = relay GND.\n'
                     'U1 and U2 are DIP-8, pins drawn in physical order (top view, notch next to pin 1).\n'
                     'At each IC: 100nF + 10µF from pin 8 to ground and from pin 4 to ground.\n'
                     'Only one relay on at a time. Relay module VCC from 3V3, IN is active-low.'),
}[LANG]

schemdraw.config(fontsize=11)
d = schemdraw.Drawing(show=False)
d.config(unit=2.6, margin=2.0)


def W(*pts):
    for a, b in zip(pts, pts[1:]):
        d.add(elm.Line().endpoints(a, b))


def DOT(p, open_=False):
    d.add(elm.Dot(open=open_).at(p))


def RES(a, b, lbl, loc='top', **kw):
    d.add(elm.Resistor().endpoints(a, b).label(lbl, loc=loc, **kw))


def CAP(a, b, lbl, loc='top', **kw):
    d.add(elm.Capacitor().endpoints(a, b).label(lbl, loc=loc, **kw))


def GND(p):
    d.add(elm.Ground().at(p))


def TXT(p, s, **kw):
    d.add(elm.Label().at(p).label(s, **kw))


def box(x1, y1, x2, y2):
    W((x1, y1), (x2, y1), (x2, y2), (x1, y2), (x1, y1))


def dip8(x, y, name, part, names):
    """DIP-8 drawn in physical order. x,y = top-left of body. Pin pitch 2.0.
    Returns dict pin -> stub end point."""
    w, pitch, stub = 5.2, 2.0, 0.8
    top = y
    bot = y - 3 * pitch - 1.6
    box(x, top, x + w, bot)
    # notch
    d.add(elm.Arc2(k=0.5).at((x + w / 2 + 0.35, top)).to((x + w / 2 - 0.35, top)))
    TXT((x + w / 2, top + 0.45), f'{name}  {part}', fontsize=12)
    P = {}
    for i in range(4):
        yy = top - 0.8 - i * pitch
        # left: 1..4
        pl = (x - stub, yy)
        W((x, yy), pl)
        P[i + 1] = pl
        TXT((x + 0.15, yy), f'{i + 1} {names[i + 1]}', halign='left', fontsize=9)
        # right: 8..5
        pr = (x + w + stub, yy)
        W((x + w, yy), pr)
        P[8 - i] = pr
        TXT((x + w - 0.15, yy), f'{names[8 - i]} {8 - i}', halign='right', fontsize=9)
    return P


def bat54s(cx, yline, ybus):
    """BAT54S in SOT-23, drawn like the real part (top view rotated 180 deg):
    single pin 3 (common) faces the signal line, pins 2 and 1 face away.
    pin 3 -> signal line, pin 2 -> 3V3, pin 1 -> GND."""
    yb = yline + 0.7
    yt = yb + 1.3
    box(cx - 1.1, yb, cx + 1.1, yt)
    TXT((cx, (yb + yt) / 2), 'BAT54S', fontsize=8)
    # pin 3 (single side)
    W((cx, yb), (cx, yline))
    DOT((cx, yline))
    TXT((cx + 0.3, yb - 0.3), '3', fontsize=7)
    # pin 2 -> 3V3
    x2 = cx - 0.6
    W((x2, yt), (x2, ybus))
    DOT((x2, ybus))
    TXT((x2 - 0.3, yt + 0.3), '2', fontsize=7)
    # pin 1 -> GND
    x1 = cx + 0.6
    W((x1, yt), (x1, yt + 0.4), (x1 + 0.9, yt + 0.4))
    TXT((x1 + 0.3, yt + 0.6), '1', fontsize=7)
    GND((x1 + 0.9, yt + 0.4))


NAMES = {1: 'OUT A', 2: '−IN A', 3: '+IN A', 4: 'V−', 5: '+IN B', 6: '−IN B', 7: 'OUT B', 8: 'V+'}

Y12P, Y12N = 24.0, -24.0
Y33 = -10.0          # 3V3 bus
YRA, YRB = -13.0, -15.5   # ADC A / ADC B return lines

# ================= ESP32 =================
esp = elm.Ic(pins=[
    elm.IcPin(name='GPIO35 (ADC B)', side='right', anchorname='ADCB'),
    elm.IcPin(name='GPIO34 (ADC A)', side='right', anchorname='ADCA'),
    elm.IcPin(name='GPIO25 (DAC)', side='right', anchorname='DAC'),
    elm.IcPin(name='GND', side='left', anchorname='GND'),
    elm.IcPin(name='3V3', side='left', anchorname='V33'),
    elm.IcPin(name='5V', side='left', anchorname='V5'),
    elm.IcPin(name='GPIO32', side='left', anchorname='G32'),
    elm.IcPin(name='GPIO27', side='left', anchorname='G27'),
    elm.IcPin(name='GPIO26', side='left', anchorname='G26'),
], pinspacing=1.6, edgepadH=0.8, size=(4.2, 11)).at((0, 0)).label('ESP32', loc='top', fontsize=14)
d.add(esp)
E = esp.absanchors
W(E['GND'], (-1.0, E['GND'][1]))
GND((-1.0, E['GND'][1]))

# 3V3 bus
X33 = -2.4
W(E['V33'], (X33, E['V33'][1]), (X33, Y33), (47.0, Y33))
TXT((3.0, Y33 + 0.35), '3V3', fontsize=10)

# ================= U1 (NE5532) =================
U1 = dip8(17.0, 12.0, 'U1', 'NE5532', NAMES)
yDAC = U1[2][1]
W(E['DAC'], (6.0, E['DAC'][1]), (6.0, yDAC))
CAP((6.0, yDAC), (8.6, yDAC), f"C1 2.2{T['uF']}\n{T['film']}")
RES((8.6, yDAC), (11.2, yDAC), 'R1 10k')
W((11.2, yDAC), U1[2])
DOT((13.6, yDAC))
RES((13.6, yDAC), (13.6, U1[1][1]), 'R2 45k\n(18k+18k+10k+1k)', loc='bottom')
W((13.6, U1[1][1]), U1[1])
xA0 = 15.0
DOT((xA0, U1[1][1]))
yA = 15.0
W((xA0, U1[1][1]), (xA0, yA))
TXT((xA0 - 0.5, yA - 0.6), 'A', fontsize=13)
W(U1[3], (14.6, U1[3][1]))
RES((14.6, U1[3][1]), (14.6, U1[3][1] - 2.6), 'R3 10k', loc='bottom')
GND((14.6, U1[3][1] - 2.6))
xU1n = 15.6
W(U1[4], (xU1n, U1[4][1]), (xU1n, Y12N))
DOT((xU1n, Y12N))
DOT((xU1n, U1[4][1] - 3.0))
W((xU1n, U1[4][1] - 3.0), (xU1n - 1.2, U1[4][1] - 3.0))
CAP((xU1n - 1.2, U1[4][1] - 3.0), (xU1n - 1.2, U1[4][1] - 5.6), f"100{T['nF']}‖10{T['uF']}", loc='top', fontsize=8)
GND((xU1n - 1.2, U1[4][1] - 5.6))
xU1p = 23.0
W(U1[8], (xU1p, U1[8][1]), (xU1p, Y12P))
DOT((xU1p, Y12P))
DOT((xU1p, 20.5))
W((xU1p, 20.5), (xU1p + 1.2, 20.5))
CAP((xU1p + 1.2, 20.5), (xU1p + 1.2, 17.9), f"100{T['nF']}‖10{T['uF']}", loc='bottom', fontsize=8)
GND((xU1p + 1.2, 17.9))

# scaler A (unit B)
N7 = (25.6, U1[7][1])
N6 = (25.6, U1[6][1])
W(U1[7], N7)
W(U1[6], N6)
DOT(N7)
DOT(N6)
RES(N7, N6, '10k', loc='bottom')
xAbus = 30.0
RES((xAbus, U1[6][1]), (xAbus - 2.6, U1[6][1]), '100k')
W((xAbus - 2.6, U1[6][1]), N6)
yv = U1[5][1]
W(U1[5], (25.0, yv))
DOT((25.0, yv))
TXT((24.8, yv + 0.45), 'Vref≈1.18' + T['v'], halign='right', fontsize=9)
RES((25.0, yv), (25.0, yv - 2.6), '10k', loc='top', fontsize=9)
GND((25.0, yv - 2.6))
W((25.0, yv), (26.4, yv))
DOT((26.4, yv))
CAP((26.4, yv), (26.4, yv - 2.6), f"100{T['nF']}", loc='bottom', fontsize=9)
GND((26.4, yv - 2.6))
RES((26.4, yv), (29.0, yv), '18k', fontsize=9)
W((29.0, yv), (29.0, Y33))
DOT((29.0, Y33))
# output A
xOA = 31.6
W(N7, (xOA, N7[1]), (xOA, YRA), (29.0 - 0.6, YRA))
RES((28.4, YRA), (25.8, YRA), '1k', fontsize=9)
CA = (24.0, YRA)
W((25.8, YRA), CA)
bat54s(CA[0], YRA, Y33)
xAesp = 7.4
W(CA, (xAesp, YRA), (xAesp, E['ADCA'][1]), E['ADCA'])

# ================= relays + Rs =================
ys = [yA, yA - 1.8, yA - 3.6]
BW = 3.6
BX = [xAbus + 1.0 + i * 4.6 for i in range(3)]
XRES = xAbus + 1.0 + 2 * 4.6 + BW + 1.0
yb, yt = yA + 2.6, yA + 4.8
Y5 = yt + 0.6
LV = [yt + 1.2, yt + 1.6, yt + 2.0]
YTOP = yt + 2.5
W((xA0, yA), (xAbus, yA))
W((xAbus, yA), (xAbus, U1[6][1]))
vcc_x = []
for i, (yy, (k, r)) in enumerate(zip(ys, [('K1', '1k'), ('K2', '10k'), ('K3', '100k')])):
    bx = BX[i]
    xc, xn, xnc = bx + 0.6, bx + 1.8, bx + 3.0
    box(bx, yb, bx + BW, yt)
    TXT((bx + BW / 2 + 0.2, yb + 1.45), f"{T['relay']} {k}", fontsize=10)
    TXT((xc, yt - 0.25), 'IN', valign='top', fontsize=8)
    TXT((xnc, yt - 0.25), 'VCC', valign='top', fontsize=8)
    TXT((bx + 0.12, yb + 0.85), 'GND', halign='left', fontsize=8)
    W((bx, yb + 0.85), (bx - 0.45, yb + 0.85))
    GND((bx - 0.45, yb + 0.85))
    for x_, t in ((xc, 'COM'), (xn, 'NO'), (xnc, 'NC')):
        TXT((x_, yb + 0.25), t, valign='bottom', fontsize=8)
    W((xnc, yb), (xnc, yb - 0.5))
    d.add(elm.Dot(open=True).at((xnc, yb - 0.5)).label(T['nc'], loc='right', fontsize=7))
    W((xAbus, yy), (xc, yy))
    DOT((xAbus, yy))
    W((xc, yy), (xc, yb))
    W((xn, yb), (xn, yy), (XRES, yy))
    RES((XRES, yy), (XRES + 2.6, yy), r)
    W((XRES + 2.6, yy), (XRES + 3.2, yy))
    W((xnc, yt), (xnc, Y5))
    DOT((xnc, Y5))
    vcc_x.append(xnc)
    W((xc, yt), (xc, LV[i]))
xB = XRES + 3.2
W((xB, ys[0]), (xB, ys[-1]))
DOT((xB, ys[1]))
DOT((xB, ys[0]))
TXT((xB, ys[0] + 0.6), 'B', fontsize=13)
xT = xB + 2.2
W((xB, ys[0]), (xT, ys[0]), (xT + 2.2, ys[0]))
DOT((xT, ys[0]))
d.add(elm.Dot(open=True).at((xT + 2.2, ys[0])).label(T['red'], loc='right'))
d.add(elm.Diode().endpoints((xT, ys[0]), (xT, ys[0] - 3.2)).label(T['tvs'], loc='bottom', fontsize=9))
DOT((xT, ys[0] - 3.2))
W((xT, ys[0] - 3.2), (xT + 2.2, ys[0] - 3.2))
d.add(elm.Dot(open=True).at((xT + 2.2, ys[0] - 3.2)).label(T['black'], loc='right'))
W((xT, ys[0] - 3.2), (xT, ys[0] - 3.8))
GND((xT, ys[0] - 3.8))

# relay VCC from 3V3 (as built: on 5V the modules do not release from 3.3 V logic),
# IN active-low. 5V feeds only the A0512S.
X5 = -9.8
W(E['V5'], (X5, E['V5'][1]))
xr = BX[-1] + BW + 1.0
DOT((X33, E['V33'][1]))
W((X33, E['V33'][1]), (X33, YTOP), (xr, YTOP), (xr, Y5), (vcc_x[0], Y5))
TXT((xr - 0.6, Y5 + 0.3), '3V3', fontsize=9)
for i, pin in enumerate(('G26', 'G27', 'G32')):
    xr_i = -0.9 - 0.4 * i
    W(E[pin], (xr_i, E[pin][1]), (xr_i, LV[i]), (BX[i] + 0.6, LV[i]))

# ================= A0512S =================
box(-16.5, -14.0, -12.5, -6.0)
TXT((-14.5, -5.6), 'A0512S-1W', fontsize=11)
P = {'VP': -7.0, 'VIN': -8.5, 'DGND': -10.0, 'COM': -11.5, 'VN': -13.0}
for an, txt in (('VP', '+Vo (5)'), ('VIN', 'Vin (2)'), ('DGND', 'GND (1)'), ('COM', 'COM (4)'), ('VN', '−Vo (3)')):
    TXT((-12.7, P[an]), txt, halign='right', fontsize=10)
W((X5, E['V5'][1]), (X5, P['VIN']), (-12.5, P['VIN']))
W((-12.5, P['DGND']), (-11.7, P['DGND']))
GND((-11.7, P['DGND']))
W((-12.5, P['COM']), (-11.7, P['COM']))
GND((-11.7, P['COM']))
XU2p = 64.0
W((-12.5, P['VP']), (-11.1, P['VP']), (-11.1, Y12P), (XU2p, Y12P))
TXT((5.0, Y12P + 0.4), '+12 ' + T['v'], fontsize=11)
W((-12.5, P['VN']), (-10.6, P['VN']), (-10.6, Y12N), (33.8, Y12N))
TXT((5.0, Y12N - 0.5), '−12 ' + T['v'], fontsize=11)

# ================= U2 (TL072) =================
U2 = dip8(36.0, 0.0, 'U2', 'TL072', NAMES)
yBr = 2.8
xBl = 33.0
W((xB, ys[-1]), (xB, yBr), (xBl, yBr), (xBl, U2[3][1]))
RES((xBl, U2[3][1]), (U2[3][0], U2[3][1]), '10k', fontsize=9)
xF = 34.4
W(U2[1], (xF, U2[1][1]), (xF, U2[2][1]), U2[2])
DOT((xF, U2[1][1]))
x100 = 46.4
W((xF, U2[1][1]), (xF, 1.4), (x100, 1.4), (x100, U2[6][1]))
RES((x100, U2[6][1]), (x100 - 2.6, U2[6][1]), '100k', fontsize=9)
N6b = (U2[6][0] + 0.8, U2[6][1])
N7b = (U2[7][0] + 0.8, U2[7][1])
W((x100 - 2.6, U2[6][1]), N6b)
W(U2[6], N6b)
W(U2[7], N7b)
DOT(N6b)
DOT(N7b)
RES(N7b, N6b, '10k', loc='bottom', fontsize=9)
yv2 = U2[5][1]
W(U2[5], (43.4, yv2))
DOT((43.4, yv2))
TXT((43.2, yv2 + 0.45), 'Vref≈1.18' + T['v'], halign='right', fontsize=8)
RES((43.4, yv2), (43.4, yv2 - 2.0), '10k', loc='top', fontsize=8)
GND((43.4, yv2 - 2.0))
W((43.4, yv2), (44.6, yv2))
DOT((44.6, yv2))
CAP((44.6, yv2), (44.6, yv2 - 2.0), f"100{T['nF']}", loc='bottom', fontsize=8)
GND((44.6, yv2 - 2.0))
W((44.6, yv2), (44.6 + 0.0, yv2))
RES((44.6, yv2), (47.0, yv2), '18k', fontsize=8)
W((47.0, yv2), (47.0, Y33))
DOT((47.0, Y33))
# V+ / V-
W(U2[8], (XU2p, U2[8][1]), (XU2p, Y12P))
DOT((XU2p, 3.0))
W((XU2p, 3.0), (XU2p + 1.2, 3.0))
CAP((XU2p + 1.2, 3.0), (XU2p + 1.2, 0.4), f"100{T['nF']}‖10{T['uF']}", loc='bottom', fontsize=8)
GND((XU2p + 1.2, 0.4))
xU2n = 33.8
W(U2[4], (xU2n, U2[4][1]), (xU2n, Y12N))
DOT((xU2n, -11.0))
W((xU2n, -11.0), (xU2n - 1.2, -11.0))
CAP((xU2n - 1.2, -11.0), (xU2n - 1.2, -13.6), f"100{T['nF']}‖10{T['uF']}", loc='top', fontsize=8)
GND((xU2n - 1.2, -13.6))
# output B
xOB = 50.0
W(N7b, (xOB, N7b[1]), (xOB, YRB), (40.0, YRB))
RES((40.0, YRB), (37.4, YRB), '1k', fontsize=9)
CB = (36.0, YRB)
W((37.4, YRB), CB)
bat54s(CB[0], YRB, Y33)
xBesp = 6.2
W(CB, (xBesp, YRB), (xBesp, E['ADCB'][1]), E['ADCB'])

TXT((-16.5, Y12N - 3.0), T['notes'], halign='left', valign='top', fontsize=10)

out = sys.argv[2] if len(sys.argv) > 2 else 'schematic.png'
d.save(out, dpi=120 if out.endswith('.png') else 72, transparent=False)
