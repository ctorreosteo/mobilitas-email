#!/usr/bin/env python3
"""Disegna le illustrazioni natalizie delle email Natale 2026 e le salva in img/.

Uso:  python3 grafiche.py            (tutte)
      python3 grafiche.py testata    (solo quelle il cui nome contiene "testata")

Ogni illustrazione è un disegno vettoriale (SVG) fotografato con Chrome a doppia
risoluzione. I colori sono quelli del brand (blu notte, verde menta) più i colori
del Natale (abete, rosso, oro). Niente nero: il nero è il colore del Black Friday.
"""
import math
import os
import random
import subprocess
import sys
import tempfile

from PIL import Image

QUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(QUI, "img")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

MENTA = "#72FA93"
ORO = "#F2C66D"
ROSSO = "#D8343B"
NOTTE = "#002552"

DEFS = """
<defs>
  <radialGradient id="b-menta" cx="35%" cy="30%" r="75%"><stop offset="0" stop-color="#D9FFE3"/><stop offset=".35" stop-color="#72FA93"/><stop offset="1" stop-color="#138A4C"/></radialGradient>
  <radialGradient id="b-rosso" cx="35%" cy="30%" r="75%"><stop offset="0" stop-color="#FF9A9A"/><stop offset=".35" stop-color="#E23A41"/><stop offset="1" stop-color="#8E1219"/></radialGradient>
  <radialGradient id="b-oro" cx="35%" cy="30%" r="75%"><stop offset="0" stop-color="#FFF6D6"/><stop offset=".35" stop-color="#F6CB6B"/><stop offset="1" stop-color="#B97A12"/></radialGradient>
  <radialGradient id="b-perla" cx="35%" cy="30%" r="75%"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".45" stop-color="#EEF3FA"/><stop offset="1" stop-color="#9FB3CF"/></radialGradient>
  <radialGradient id="b-notte" cx="35%" cy="30%" r="75%"><stop offset="0" stop-color="#7FA6E0"/><stop offset=".35" stop-color="#1D4C93"/><stop offset="1" stop-color="#002552"/></radialGradient>
  <linearGradient id="g-oro" x1="0" x2="1"><stop offset="0" stop-color="#FCE7A8"/><stop offset=".5" stop-color="#F2C66D"/><stop offset="1" stop-color="#C58A1E"/></linearGradient>
  <linearGradient id="g-oro-v" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#FCE7A8"/><stop offset="1" stop-color="#D49A2A"/></linearGradient>
  <linearGradient id="g-fiocco" x1="0" x2="1" y1="0" y2="1"><stop offset="0" stop-color="#F0565C"/><stop offset=".55" stop-color="#D8343B"/><stop offset="1" stop-color="#A51D24"/></linearGradient>
  <linearGradient id="g-fiocco-s" x1="0" x2="1" y1="0" y2="1"><stop offset="0" stop-color="#A51D24"/><stop offset="1" stop-color="#7C1118"/></linearGradient>
  <linearGradient id="g-abete" x1="0" x2="1"><stop offset="0" stop-color="#2C9A68"/><stop offset=".5" stop-color="#14664A"/><stop offset="1" stop-color="#0A3A2E"/></linearGradient>
  <linearGradient id="g-abete-notte" x1="0" x2="1"><stop offset="0" stop-color="#1E7B5C"/><stop offset=".5" stop-color="#0F4E44"/><stop offset="1" stop-color="#0A3A38"/></linearGradient>
  <linearGradient id="g-abete-lontano" x1="0" x2="1"><stop offset="0" stop-color="#1B4B7A"/><stop offset="1" stop-color="#0A2750"/></linearGradient>
  <linearGradient id="g-neve" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#C9DCF3"/></linearGradient>
  <filter id="sfoca2" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2"/></filter>
  <filter id="sfoca4" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="4"/></filter>
  <filter id="sfoca8" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="8"/></filter>
  <filter id="sfoca30" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="30"/></filter>
  <filter id="ombra" x="-30%" y="-30%" width="160%" height="180%"><feDropShadow dx="0" dy="3" stdDeviation="3" flood-color="#002552" flood-opacity=".28"/></filter>
</defs>
"""


# ---------------------------------------------------------------- mattoni

def f(v):
    return f"{v:.1f}"


def bez(p0, p1, p2, t):
    """Punto e direzione su una curva quadratica."""
    x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
    y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
    dx = 2 * (1 - t) * (p1[0] - p0[0]) + 2 * t * (p2[0] - p1[0])
    dy = 2 * (1 - t) * (p1[1] - p0[1]) + 2 * t * (p2[1] - p1[1])
    return x, y, math.atan2(dy, dx)


def punti_curva(segmenti, passo=2.0):
    pts = []
    for p0, p1, p2 in segmenti:
        lung = math.dist(p0, p1) + math.dist(p1, p2)
        n = max(2, int(lung / passo))
        for i in range(n):
            pts.append(bez(p0, p1, p2, i / n))
    return pts


def ghirlanda(segmenti, rng, spessore=1.0, luci=True, bacche=True, neve=False, passo_luci=34):
    """Festone di abete: migliaia di aghi a strati, luci calde, bacche rosse."""
    pts = punti_curva(segmenti, 1.6)
    out = []
    strati = [
        ("#0B3B2C", 3.0, (15, 25), 1.00),
        ("#0C4633", 2.6, (13, 23), 1.00),
        ("#156B4A", 2.2, (11, 21), 0.85),
        ("#1F8C5D", 1.8, (9, 18), 0.55),
        ("#49C285", 1.3, (7, 14), 0.22),
    ]
    for colore, larg, (l0, l1), prob in strati:
        d = []
        for x, y, a in pts:
            for lato in (-1, 1):
                if rng.random() > prob:
                    continue
                verso = a if rng.random() > 0.22 else a + math.pi
                ang = verso + lato * rng.uniform(0.30, 1.20)
                lung = rng.uniform(l0, l1) * spessore
                sx = x + rng.uniform(-3, 3) * spessore
                sy = y + rng.uniform(-3, 3) * spessore
                d.append(f"M{f(sx)},{f(sy)}L{f(sx + lung * math.cos(ang))},{f(sy + lung * math.sin(ang))}")
        out.append(f'<path d="{"".join(d)}" stroke="{colore}" stroke-width="{larg * spessore:.2f}" stroke-linecap="round" fill="none"/>')
    if neve:
        d = []
        for x, y, a in pts[::3]:
            if rng.random() < 0.5:
                ang = -math.pi / 2 + rng.uniform(-0.9, 0.9)
                lung = rng.uniform(5, 13) * spessore
                sx, sy = x + rng.uniform(-6, 6), y - rng.uniform(2, 9) * spessore
                d.append(f"M{f(sx)},{f(sy)}L{f(sx + lung * math.cos(ang))},{f(sy + lung * math.sin(ang))}")
        out.append(f'<path d="{"".join(d)}" stroke="#FFFFFF" stroke-opacity=".85" stroke-width="{2.2 * spessore:.2f}" stroke-linecap="round" fill="none"/>')
    lung_tot = 0
    prossima_luce, prossima_bacca = passo_luci * 0.5, passo_luci * 1.1
    prec = pts[0]
    for x, y, a in pts:
        lung_tot += math.dist((x, y), prec[:2])
        prec = (x, y, a)
        if bacche and lung_tot >= prossima_bacca:
            prossima_bacca += passo_luci * rng.uniform(1.7, 2.5)
            bx, by = x + rng.uniform(-4, 4), y + rng.uniform(2, 8) * spessore
            for ox, oy in ((0, 0), (5.5, 2.5), (1.5, 6)):
                out.append(f'<circle cx="{f(bx + ox)}" cy="{f(by + oy)}" r="3.4" fill="url(#b-rosso)"/>')
        if luci and lung_tot >= prossima_luce:
            prossima_luce += passo_luci * rng.uniform(0.8, 1.2)
            lx, ly = x + rng.uniform(-5, 5), y + rng.uniform(-7, 7) * spessore
            out.append(f'<circle cx="{f(lx)}" cy="{f(ly)}" r="10" fill="#FFD36B" opacity=".55" filter="url(#sfoca4)"/>')
            out.append(f'<circle cx="{f(lx)}" cy="{f(ly)}" r="3.3" fill="#FFE9A9"/><circle cx="{f(lx - 0.8)}" cy="{f(ly - 0.8)}" r="1.3" fill="#FFFFFF"/>')
    return "".join(out)


def pallina(cx, cy, r, colore, filo_da=None, alone=False):
    """Pallina di Natale con cappuccio dorato, riflesso e filo."""
    out = []
    if filo_da is not None:
        out.append(f'<line x1="{f(cx)}" y1="{f(filo_da)}" x2="{f(cx)}" y2="{f(cy - r - 6)}" stroke="#D9A93F" stroke-width="1.1"/>')
    if alone:
        out.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r * 1.25)}" fill="{alone}" opacity=".45" filter="url(#sfoca8)"/>')
    cw = r * 0.46
    out.append(f'<circle cx="{f(cx)}" cy="{f(cy - r - 5.5)}" r="{f(cw * 0.42)}" fill="none" stroke="#D9A93F" stroke-width="1.3"/>')
    out.append(f'<rect x="{f(cx - cw / 2)}" y="{f(cy - r - 4)}" width="{f(cw)}" height="{f(r * 0.30 + 3)}" rx="1.6" fill="url(#g-oro)"/>')
    out.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}" fill="url(#b-{colore})"/>')
    # fascia decorata
    out.append(f'<path d="M{f(cx - r * 0.96)},{f(cy + r * 0.10)}Q{f(cx)},{f(cy + r * 0.52)} {f(cx + r * 0.96)},{f(cy + r * 0.10)}" stroke="#FFFFFF" stroke-opacity=".38" stroke-width="{f(max(1, r * 0.09))}" fill="none"/>')
    out.append(f'<path d="M{f(cx - r * 0.90)},{f(cy + r * 0.36)}Q{f(cx)},{f(cy + r * 0.80)} {f(cx + r * 0.90)},{f(cy + r * 0.36)}" stroke="#FFFFFF" stroke-opacity=".22" stroke-width="{f(max(1, r * 0.07))}" fill="none"/>')
    out.append(f'<ellipse cx="{f(cx - r * 0.36)}" cy="{f(cy - r * 0.42)}" rx="{f(r * 0.26)}" ry="{f(r * 0.15)}" transform="rotate(-32 {f(cx - r * 0.36)} {f(cy - r * 0.42)})" fill="#FFFFFF" opacity=".85"/>')
    out.append(f'<circle cx="{f(cx + r * 0.42)}" cy="{f(cy + r * 0.46)}" r="{f(r * 0.10)}" fill="#FFFFFF" opacity=".35"/>')
    return "".join(out)


def stella(cx, cy, r, colore="#FFFFFF", op=1.0):
    """Scintilla a quattro punte."""
    k = r * 0.16
    return (f'<path d="M{f(cx)},{f(cy - r)}Q{f(cx + k)},{f(cy - k)} {f(cx + r)},{f(cy)}Q{f(cx + k)},{f(cy + k)} {f(cx)},{f(cy + r)}'
            f'Q{f(cx - k)},{f(cy + k)} {f(cx - r)},{f(cy)}Q{f(cx - k)},{f(cy - k)} {f(cx)},{f(cy - r)}Z" fill="{colore}" opacity="{op}"/>')


def stella5(cx, cy, r, fill="url(#g-oro-v)"):
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.45
        a = -math.pi / 2 + i * math.pi / 5
        pts.append(f"{f(cx + rr * math.cos(a))},{f(cy + rr * math.sin(a))}")
    return f'<polygon points="{" ".join(pts)}" fill="{fill}" stroke="#E0A93A" stroke-width=".6" stroke-linejoin="round"/>'


def fiocco_neve(cx, cy, r, colore="#FFFFFF", op=0.8, larg=1.2):
    d = []
    for i in range(6):
        a = i * math.pi / 3
        ex, ey = cx + r * math.cos(a), cy + r * math.sin(a)
        d.append(f"M{f(cx)},{f(cy)}L{f(ex)},{f(ey)}")
        for t in (0.55, 0.8):
            px, py = cx + r * t * math.cos(a), cy + r * t * math.sin(a)
            for s in (-1, 1):
                b = a + s * math.pi / 3.2
                l = r * 0.26
                d.append(f"M{f(px)},{f(py)}L{f(px + l * math.cos(b))},{f(py + l * math.sin(b))}")
    return f'<path d="{"".join(d)}" stroke="{colore}" stroke-opacity="{op}" stroke-width="{larg}" stroke-linecap="round" fill="none"/>'


def fiocco(cx, cy, s=1.0, oro=False):
    """Fiocco di nastro (rosso, oppure oro)."""
    a, b = ("url(#g-oro)", "#B97A12") if oro else ("url(#g-fiocco)", "url(#g-fiocco-s)")
    nodo = "#E0A93A" if oro else "#C0272E"
    g = f'<g transform="translate({f(cx)} {f(cy)}) scale({s})" filter="url(#ombra)">'
    for m in (1, -1):
        g += f'<g transform="scale({m} 1)">'
        g += f'<path d="M-2,3C-9,14 -15,27 -19,41L-10,36L-5,43C-2,29 0,16 3,5Z" fill="{b}"/>'
        g += f'<path d="M-2,3C-9,14 -15,27 -19,41L-12,37C-9,26 -5,14 1,4Z" fill="{a}"/>'
        g += f'<path d="M0,0C-9,-19 -39,-25 -43,-6C-45,10 -16,11 0,0Z" fill="{a}"/>'
        g += f'<path d="M0,0C-12,-8 -29,-11 -34,-4C-30,4 -13,5 0,0Z" fill="{b}"/>'
        g += '<path d="M-6,-8C-17,-17 -31,-18 -38,-10" stroke="#FFFFFF" stroke-opacity=".35" stroke-width="1.6" fill="none" stroke-linecap="round"/>'
        g += "</g>"
    g += f'<rect x="-7" y="-7" width="14" height="14" rx="4.5" fill="{nodo}"/>'
    g += '<rect x="-5" y="-6" width="4" height="12" rx="2" fill="#FFFFFF" opacity=".25"/>'
    return g + "</g>"


def abete(x, base, h, w, piani=4, grad="g-abete", neve=True, luci=None, rng=None, punta=False):
    """Abete a piani, con la neve sui rami."""
    out = [f'<rect x="{f(x - w * 0.045)}" y="{f(base - h * 0.12)}" width="{f(w * 0.09)}" height="{f(h * 0.13)}" fill="#4A2F1E"/>']
    cima, fondo = base - h, base - h * 0.08
    passo = (fondo - cima) / (piani + 0.9)
    alt = passo * 1.9
    piani_xy = []
    for i in reversed(range(piani)):
        ty = cima + i * passo
        by = ty + alt
        mezzo = w / 2 * (0.42 + 0.58 * (i + 1) / piani)
        piani_xy.append((ty, by, mezzo))
        out.append(f'<path d="M{f(x)},{f(ty)}Q{f(x + mezzo * 0.42)},{f(ty + alt * 0.62)} {f(x + mezzo)},{f(by)}'
                   f'Q{f(x + mezzo * 0.5)},{f(by - alt * 0.10)} {f(x)},{f(by - alt * 0.04)}'
                   f'Q{f(x - mezzo * 0.5)},{f(by - alt * 0.10)} {f(x - mezzo)},{f(by)}'
                   f'Q{f(x - mezzo * 0.42)},{f(ty + alt * 0.62)} {f(x)},{f(ty)}Z" fill="url(#{grad})"/>')
        if neve:
            out.append(f'<path d="M{f(x)},{f(ty)}Q{f(x + mezzo * 0.30)},{f(ty + alt * 0.44)} {f(x + mezzo * 0.62)},{f(ty + alt * 0.74)}'
                       f'Q{f(x + mezzo * 0.40)},{f(ty + alt * 0.58)} {f(x + mezzo * 0.20)},{f(ty + alt * 0.70)}'
                       f'Q{f(x)},{f(ty + alt * 0.52)} {f(x - mezzo * 0.22)},{f(ty + alt * 0.72)}'
                       f'Q{f(x - mezzo * 0.44)},{f(ty + alt * 0.56)} {f(x - mezzo * 0.66)},{f(ty + alt * 0.78)}'
                       f'Q{f(x - mezzo * 0.32)},{f(ty + alt * 0.44)} {f(x)},{f(ty)}Z" fill="url(#g-neve)" opacity=".96"/>')
    if luci and rng:
        for ty, by, mezzo in piani_xy:
            for _ in range(luci):
                t = rng.uniform(0.55, 0.95)
                lx = x + rng.uniform(-1, 1) * mezzo * t * 0.85
                ly = ty + alt * t
                col = rng.choice(["#FFD36B", "#FFD36B", "#FF6B6B", MENTA, "#FFFFFF"])
                out.append(f'<circle cx="{f(lx)}" cy="{f(ly)}" r="4.5" fill="{col}" opacity=".6" filter="url(#sfoca2)"/><circle cx="{f(lx)}" cy="{f(ly)}" r="1.7" fill="{col}"/>')
    if punta:
        out.append(f'<circle cx="{f(x)}" cy="{f(cima - 3)}" r="11" fill="#FFD36B" opacity=".6" filter="url(#sfoca4)"/>')
        out.append(stella5(x, cima - 3, max(6, w * 0.085)))
    return "".join(out)


def casa(x, base, w, h, tetto, muro="#213C72", finestre=2, camino=True):
    """Casetta con le finestre accese e la neve sul tetto."""
    out = []
    out.append(f'<ellipse cx="{f(x + w / 2)}" cy="{f(base + 4)}" rx="{f(w * 0.95)}" ry="{f(h * 0.34)}" fill="#FFC95C" opacity=".38" filter="url(#sfoca8)"/>')
    if camino:
        out.append(f'<rect x="{f(x + w * 0.68)}" y="{f(base - h - tetto * 0.92)}" width="{f(w * 0.13)}" height="{f(tetto * 0.8)}" fill="#16294F"/>')
        out.append(f'<rect x="{f(x + w * 0.66)}" y="{f(base - h - tetto * 0.98)}" width="{f(w * 0.17)}" height="{f(tetto * 0.16)}" rx="2" fill="#FFFFFF"/>')
        sx, sy = x + w * 0.745, base - h - tetto
        out.append(f'<path d="M{f(sx)},{f(sy)}c-7,-9 8,-13 1,-23c-6,-9 7,-13 2,-23" stroke="#FFFFFF" stroke-opacity=".30" stroke-width="4.5" stroke-linecap="round" fill="none" filter="url(#sfoca2)"/>')
    out.append(f'<rect x="{f(x)}" y="{f(base - h)}" width="{f(w)}" height="{f(h + 2)}" fill="{muro}"/>')
    out.append(f'<rect x="{f(x)}" y="{f(base - h)}" width="{f(w)}" height="{f(h * 0.16)}" fill="#0B1E44" opacity=".5"/>')
    # tetto innevato
    out.append(f'<path d="M{f(x - w * 0.10)},{f(base - h + 2)}L{f(x + w / 2)},{f(base - h - tetto)}L{f(x + w * 1.10)},{f(base - h + 2)}Z" fill="#16294F"/>')
    out.append(f'<path d="M{f(x - w * 0.13)},{f(base - h + 3)}Q{f(x + w * 0.2)},{f(base - h - tetto * 0.62)} {f(x + w / 2)},{f(base - h - tetto - 3)}'
               f'Q{f(x + w * 0.8)},{f(base - h - tetto * 0.62)} {f(x + w * 1.13)},{f(base - h + 3)}'
               f'Q{f(x + w * 1.02)},{f(base - h + 5)} {f(x + w * 0.96)},{f(base - h - 1)}'
               f'Q{f(x + w * 0.75)},{f(base - h - tetto * 0.50)} {f(x + w / 2)},{f(base - h - tetto * 0.76)}'
               f'Q{f(x + w * 0.25)},{f(base - h - tetto * 0.50)} {f(x + w * 0.04)},{f(base - h - 1)}'
               f'Q{f(x - w * 0.02)},{f(base - h + 5)} {f(x - w * 0.13)},{f(base - h + 3)}Z" fill="url(#g-neve)"/>')
    fw, fh = w * 0.20, h * 0.34
    posti = [0.14, 0.66] if finestre == 2 else [0.12, 0.40, 0.68]
    for p in posti:
        fx, fy = x + w * p, base - h * 0.74
        out.append(f'<rect x="{f(fx - 3)}" y="{f(fy - 3)}" width="{f(fw + 6)}" height="{f(fh + 6)}" fill="#FFC95C" opacity=".65" filter="url(#sfoca4)"/>')
        out.append(f'<rect x="{f(fx)}" y="{f(fy)}" width="{f(fw)}" height="{f(fh)}" rx="1.5" fill="#FFD77E"/>')
        out.append(f'<path d="M{f(fx + fw / 2)},{f(fy)}v{f(fh)}M{f(fx)},{f(fy + fh / 2)}h{f(fw)}" stroke="#7A4E12" stroke-width="1"/>')
        out.append(f'<rect x="{f(fx - 1.5)}" y="{f(fy + fh)}" width="{f(fw + 3)}" height="2.4" rx="1.2" fill="#FFFFFF"/>')
    if finestre == 2:
        dw = w * 0.17
        dx, dy = x + w * 0.415, base - h * 0.60
        out.append(f'<rect x="{f(dx)}" y="{f(dy)}" width="{f(dw)}" height="{f(h * 0.62)}" rx="2" fill="#8E1F26"/>')
        out.append(f'<circle cx="{f(dx + dw / 2)}" cy="{f(dy + h * 0.17)}" r="{f(dw * 0.30)}" fill="none" stroke="#2FA56F" stroke-width="2"/>')
        out.append(f'<circle cx="{f(dx + dw / 2)}" cy="{f(dy + h * 0.17 + dw * 0.30)}" r="1.3" fill="#FF5A5A"/>')
    return "".join(out)


def agrifoglio_foglia(lung=34, colore="url(#g-abete)"):
    k = lung / 32
    d = ("M0,0C4,-6 7,-9 9,-5C11,-12 16,-13 17,-6C20,-12 25,-11 25,-5C27,-7 30,-4 32,0"
         "C30,4 27,7 25,5C25,11 20,12 17,6C16,13 11,12 9,5C7,9 4,6 0,0Z")
    return (f'<g transform="scale({k:.3f})"><path d="{d}" fill="{colore}"/>'
            '<path d="M1,0L31,0" stroke="#0A3A2E" stroke-width="1" stroke-linecap="round" opacity=".7"/>'
            '<path d="M9,0l3,-4M17,0l3,-4.5M9,0l3,4M17,0l3,4.5" stroke="#0A3A2E" stroke-width=".7" stroke-linecap="round" opacity=".5"/>'
            '<path d="M4,-2C9,-6 16,-8 24,-6" stroke="#8FE5B4" stroke-opacity=".45" stroke-width="1" fill="none" stroke-linecap="round"/></g>')


def agrifoglio(cx, cy, s=1.0, rot=0):
    g = f'<g transform="translate({f(cx)} {f(cy)}) rotate({rot}) scale({s})">'
    for ang in (-152, -28, -90):
        g += f'<g transform="rotate({ang})">{agrifoglio_foglia(30 if ang != -90 else 24)}</g>'
    for ox, oy in ((-4, 2), (4, 2.5), (0, -3.5)):
        g += f'<circle cx="{ox}" cy="{oy}" r="4.6" fill="url(#b-rosso)"/><circle cx="{ox - 1.4}" cy="{oy - 1.6}" r="1.2" fill="#FFFFFF" opacity=".8"/>'
    return g + "</g>"


# ---------------------------------------------------------------- fotografia

def scatta(nome, w, h, corpo, trasparente=True, jpg=False, colori=None):
    """Fotografa il disegno (w×h punti) a doppia risoluzione e lo salva in img/."""
    os.makedirs(OUT, exist_ok=True)
    pagina = f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Caveat:wght@700&family=Fraunces:ital,opsz,wght@1,9..144,500;1,9..144,600&family=Montserrat:wght@400;700;800;900&display=swap" rel="stylesheet">
<style>html,body{{margin:0;padding:0;background:transparent;}}
.tela{{position:relative;width:{w}px;height:{h}px;overflow:hidden;font-family:Montserrat,Arial,sans-serif;}}
svg{{position:absolute;left:0;top:0;display:block;}}</style></head>
<body><div class="tela">{corpo}</div></body></html>"""
    with tempfile.TemporaryDirectory() as tmp:
        src, png = os.path.join(tmp, "p.html"), os.path.join(tmp, "p.png")
        with open(src, "w", encoding="utf-8") as fh:
            fh.write(pagina)
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=2",
                        f"--window-size={max(w, 620)},{h + 40}", "--default-background-color=00000000",
                        "--virtual-time-budget=6000", f"--screenshot={png}", "file://" + src],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        im = Image.open(png).convert("RGBA").crop((0, 0, w * 2, h * 2))
    if jpg:
        dest = os.path.join(OUT, nome + ".jpg")
        sfondo = Image.new("RGB", im.size, "#FFFFFF")
        sfondo.paste(im, mask=im.split()[3])
        sfondo.save(dest, quality=86, optimize=True, progressive=True)
    else:
        dest = os.path.join(OUT, nome + ".png")
        if not trasparente:
            im = im.convert("RGB")
        if colori:
            im = im.quantize(colors=colori, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG)
        im.save(dest, optimize=True)
    print(f"{os.path.relpath(dest, QUI):32s} {im.size[0]}x{im.size[1]}  {os.path.getsize(dest) / 1024:.0f} KB")


def svg(w, h, dentro):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{DEFS}{dentro}</svg>'


# ---------------------------------------------------------------- illustrazioni

def festone_alto():
    """Festone di abete in cima alla card, con fiocchi rossi e palline appese (su bianco)."""
    w, h = 598, 150
    rng = random.Random(7)
    seg = [((-24, 0), (150, 104), (299, 8)), ((299, 8), (448, 104), (622, 0))]
    s = ""
    # palline (dietro al festone il filo, davanti la pallina)
    appese = [(62, 96, 13, "oro"), (112, 118, 17, "rosso"), (168, 104, 12, "menta"), (226, 82, 10, "notte"),
              (372, 82, 10, "notte"), (430, 104, 12, "oro"), (486, 118, 17, "menta"), (536, 96, 13, "rosso")]
    curva = punti_curva(seg, 1.0)
    for cx, cy, r, col in appese:
        attacco = min(curva, key=lambda p: abs(p[0] - cx))[1]
        s += pallina(cx, cy, r, col, filo_da=attacco)
    s += ghirlanda(seg, rng, spessore=1.0, passo_luci=30)
    s += fiocco(299, 20, 0.86)
    s += fiocco(6, 14, 0.62)
    s += fiocco(592, 14, 0.62)
    scatta("festone_alto", w, h, svg(w, h, s), colori=255)


# Il titolo dell'email 00 (dal 15/12/2026, con le parole della landing) e quello della 00 di prima, archiviata.
TITOLO_00 = (("Mamma, papà e i nonni", "bianco", 30), ("si sono presi cura di te", "bianco", 30), ("tutta la vita.", "menta", 66))
TITOLO_00_PRIMA = (("Ti ricordi", "bianco", 40), ("chi preparava", "menta", 56), ("il Natale?", "menta", 56))


def testata(righe=TITOLO_00, nome="testata_00", corpo=66, alto=70, specchio=False, h=410, luna=486):
    """Notte di Natale: cielo, luminarie, montagne, paese innevato e il titolo.

    righe = le righe del titolo, ognuna (testo, "bianco" oppure "menta") oppure (testo, colore, grandezza);
    corpo = grandezza del carattere delle righe che non ne indicano una;
    alto = distanza del titolo dal bordo in alto;
    specchio = True gira la scena (luna e casa a sinistra, albero a destra): così ogni email ha la sua notte;
    luna = centro della luna da sinistra (486 di base; più a destra se la prima riga del titolo è lunga);
    h = altezza della testata: il paesaggio è disegnato per 500 punti e sale di quanto serve (meno cielo, testata più bassa).
    """
    w = 568
    su = 500 - h
    rng = random.Random(11)
    s = ""
    s += """<linearGradient id="cielo" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#002552"/><stop offset=".42" stop-color="#083A80"/><stop offset=".78" stop-color="#1557A8"/><stop offset="1" stop-color="#3B80CC"/></linearGradient>"""
    s += f'<rect width="{w}" height="{h}" fill="url(#cielo)"/>'
    # aurora
    s += '<ellipse cx="150" cy="190" rx="190" ry="70" fill="#72FA93" opacity=".16" filter="url(#sfoca30)"/>'
    s += '<ellipse cx="430" cy="150" rx="170" ry="60" fill="#38BDF8" opacity=".14" filter="url(#sfoca30)"/>'
    s += '<ellipse cx="284" cy="330" rx="240" ry="60" fill="#72FA93" opacity=".12" filter="url(#sfoca30)"/>'
    # stelle
    for _ in range(90):
        x, y = rng.uniform(0, w), rng.uniform(0, 330 - su)
        s += f'<circle cx="{f(x)}" cy="{f(y)}" r="{rng.choice([0.6, 0.8, 1.0, 1.3]):.1f}" fill="#FFFFFF" opacity="{rng.uniform(0.25, 0.9):.2f}"/>'
    for x, y, r, col in [(44, 96, 7, "#FFFFFF"), (528, 118, 8, ORO), (92, 262, 5, ORO), (486, 268, 5, "#FFFFFF"),
                         (300, 74, 5, "#FFFFFF"), (520, 210, 4, "#FFFFFF"), (30, 190, 4, "#FFFFFF")]:
        s += stella(x, y, r, col, 0.95)
    # luna
    s += f'<circle cx="{luna}" cy="86" r="46" fill="#FFF3C9" opacity=".20" filter="url(#sfoca8)"/>'
    s += f'<circle cx="{luna}" cy="86" r="24" fill="#FFF6DA"/><circle cx="{luna - 8}" cy="80" r="4.5" fill="#F0E2B4" opacity=".8"/><circle cx="{luna + 8}" cy="94" r="3" fill="#F0E2B4" opacity=".8"/><circle cx="{luna + 6}" cy="78" r="2" fill="#F0E2B4" opacity=".7"/>'

    # montagne (da qui in giù il paesaggio sale di «su» punti)
    s += f'<g transform="translate(0 {-su})">'
    s += '<path d="M-10,410L60,318L104,356L168,286L236,366L300,322L372,378L430,300L498,362L548,326L590,372L590,460L-10,460Z" fill="#0A2F6B"/>'
    for cima in ["M60,318L84,338L70,336L60,348L50,336L38,346Z", "M168,286L196,320L180,314L168,330L156,316L140,322Z",
                 "M430,300L456,330L442,326L430,342L418,328L402,336Z", "M300,322L318,342L306,340L300,350L292,340L280,346Z",
                 "M548,326L566,346L556,344L548,354L540,344L530,348Z"]:
        s += f'<path d="{cima}" fill="#DCE9F8" opacity=".92"/>'
    # collina lontana
    s += '<path d="M-10,404Q120,352 270,392T590,372L590,500L-10,500Z" fill="#5F86C2"/>'
    for x, b, hh in [(28, 396, 34), (52, 390, 44), (214, 390, 30), (238, 392, 40), (352, 396, 30), (540, 380, 42), (560, 384, 30), (328, 398, 22)]:
        s += abete(x, b, hh, hh * 0.56, piani=3, grad="g-abete-lontano", neve=False)
    # casetta lontana a sinistra
    s += casa(118, 388, 34, 20, 15, muro="#1B3567", finestre=2, camino=False)
    # collina di mezzo
    s += '<path d="M-10,440Q150,384 300,420T590,404L590,500L-10,500Z" fill="#A9C4E8"/>'
    # casa principale
    s += casa(372, 430, 74, 40, 30, finestre=2)
    # albero decorato della piazza
    s += abete(210, 446, 112, 70, piani=5, grad="g-abete-notte", neve=True, luci=3, rng=rng, punta=True)
    # altri abeti
    s += abete(292, 442, 52, 34, piani=4, grad="g-abete-notte")
    s += abete(476, 444, 66, 42, piani=4, grad="g-abete-notte")
    s += abete(516, 452, 44, 30, piani=3, grad="g-abete-notte")
    s += abete(108, 456, 72, 46, piani=4, grad="g-abete-notte")
    s += abete(60, 466, 46, 32, piani=3, grad="g-abete-notte")
    # neve in primo piano
    s += '<path d="M-10,470Q120,430 270,458T590,446L590,510L-10,510Z" fill="url(#g-neve)"/>'
    s += '<path d="M-10,486Q160,462 330,484T590,474L590,510L-10,510Z" fill="#FFFFFF"/>'
    s += abete(22, 500, 60, 40, piani=3, grad="g-abete-notte")
    s += abete(548, 502, 54, 36, piani=3, grad="g-abete-notte")
    s += "</g>"

    # luminarie in alto
    fili = [((-10, 4), (142, 78), (284, 10)), ((284, 10), (426, 78), (578, 4))]
    for p0, p1, p2 in fili:
        s += f'<path d="M{p0[0]},{p0[1]}Q{p1[0]},{p1[1]} {p2[0]},{p2[1]}" stroke="#4E6C9E" stroke-width="1.4" fill="none"/>'
    colori = ["#FFD36B", "#FF6B6B", MENTA, "#FFFFFF", "#7CC8FF"]
    i = 0
    for p0, p1, p2 in fili:
        for k in range(1, 10):
            x, y, a = bez(p0, p1, p2, k / 10)
            col = colori[i % len(colori)]
            i += 1
            s += f'<circle cx="{f(x)}" cy="{f(y + 9)}" r="13" fill="{col}" opacity=".55" filter="url(#sfoca4)"/>'
            s += f'<rect x="{f(x - 2.2)}" y="{f(y - 0.5)}" width="4.4" height="4.6" rx="1" fill="#2B426E"/>'
            s += f'<ellipse cx="{f(x)}" cy="{f(y + 9.5)}" rx="4.4" ry="6.2" fill="{col}"/><ellipse cx="{f(x - 1.3)}" cy="{f(y + 7.5)}" rx="1.2" ry="2.2" fill="#FFFFFF" opacity=".8"/>'
    # neve che cade
    for _ in range(46):
        x, y, r = rng.uniform(0, w), rng.uniform(40, h - 30), rng.choice([1.4, 1.8, 2.2, 2.8, 3.4])
        filtro = ' filter="url(#sfoca2)"' if r > 2.5 else ""
        s += f'<circle cx="{f(x)}" cy="{f(y)}" r="{r}" fill="#FFFFFF" opacity="{rng.uniform(0.45, 0.95):.2f}"{filtro}/>'
    for x, y, r in [(70, 150, 9), (508, 170, 8), (40, 300, 7), (536, 290, 7)]:
        s += fiocco_neve(x, y * h / 500, r, op=0.55, larg=1.1)

    rilievo_b = "0 2px 0 #1B4E92, 0 4px 0 #0B3366, 0 6px 0 rgba(0,37,82,.6), 0 18px 32px rgba(0,37,82,.55)"
    rilievo_v = "0 2px 0 #3FD86B, 0 4px 0 #23A653, 0 6px 0 rgba(0,37,82,.55), 0 0 42px rgba(114,250,147,.5), 0 18px 32px rgba(0,37,82,.5)"
    testo = f'<div style="position:absolute;left:0;top:{alto}px;width:{w}px;text-align:center;">'
    for riga, colore, *resto in righe:
        corpo_riga = resto[0] if resto else corpo
        stile = f"color:{MENTA};text-shadow:{rilievo_v};" if colore == "menta" else f"color:#FFFFFF;text-shadow:{rilievo_b};"
        testo += (f'<div style="font-size:{corpo_riga}px;line-height:{corpo_riga + 1}px;font-weight:900;'
                  f'letter-spacing:{-corpo_riga * 0.04:.1f}px;white-space:nowrap;{stile}">{riga}</div>')
    testo += "</div>"
    if specchio:
        s = f'<g transform="translate({w} 0) scale(-1 1)">{s}</g>'
    scatta(nome, w, h, svg(w, h, s) + testo, jpg=True)


def albero_landing(x, base, h, w):
    """Albero di Natale come quello della landing: tre piani a triangolo, fili di lucine a puntini, palline colorate, stella d'oro."""
    out = [f'<rect x="{f(x - w * 0.06)}" y="{f(base - h * 0.10)}" width="{f(w * 0.12)}" height="{f(h * 0.10)}" fill="#5A3A22"/>']
    piani = [(0.06, 0.44, 0.46), (0.26, 0.70, 0.74), (0.50, 0.93, 1.0)]
    colori = ["#E8434A", "#FFD27A", "#38BDF8", "#72FA93", "#FF8A8B"]
    k = 0
    sopra = []
    for su, giu, larg in reversed(piani):
        ty, by, hw = base - h + su * h, base - h + giu * h, w / 2 * larg
        th = by - ty
        out.append(f'<path d="M{f(x)},{f(ty)}L{f(x + hw)},{f(by)}L{f(x - hw)},{f(by)}Z" fill="#1F8255"/>')
        out.append(f'<path d="M{f(x)},{f(ty)}L{f(x + hw)},{f(by)}L{f(x)},{f(by)}Z" fill="#12613D"/>')
        # filo di lucine a puntini
        ex, ey = hw * 0.80, by - th * 0.20
        sopra.append(f'<path d="M{f(x - ex)},{f(ey)}Q{f(x)},{f(by + th * 0.10)} {f(x + ex)},{f(ey)}" stroke="#FFD27A" stroke-width="2.3" stroke-dasharray="0.1 5.6" stroke-linecap="round" fill="none"/>')
        # palline
        n = 2 + round(larg * 3)
        for i in range(n):
            t = (i + 0.5) / n
            px = x - hw * 0.62 + t * hw * 1.24
            py = by - th * 0.40 + abs(t - 0.5) * th * 0.10
            col = colori[k % len(colori)]
            k += 1
            sopra.append(f'<circle cx="{f(px)}" cy="{f(py)}" r="{f(w * 0.060)}" fill="{col}" opacity=".45" filter="url(#sfoca2)"/><circle cx="{f(px)}" cy="{f(py)}" r="{f(w * 0.036)}" fill="{col}"/>')
    out += sopra
    cy = base - h + 0.04 * h
    out.append(f'<circle cx="{f(x)}" cy="{f(cy)}" r="{f(w * 0.26)}" fill="#FFD27A" opacity=".55" filter="url(#sfoca8)"/>')
    out.append(stella5(x, cy, w * 0.17))
    return "".join(out)


def busta(x, y, w, h, rot=0):
    """Busta color crema con il cuore rosso: la lettera di auguri che accompagna il regalo."""
    g = f'<g transform="translate({f(x)} {f(y)}) rotate({rot})" filter="url(#ombra)">'
    g += f'<rect x="0" y="0" width="{f(w)}" height="{f(h)}" rx="3.5" fill="#FBF6EE" stroke="#E6D3AC" stroke-width="1"/>'
    g += f'<path d="M1,{f(h - 1)}L{f(w * 0.5)},{f(h * 0.48)}L{f(w - 1)},{f(h - 1)}" fill="none" stroke="#E6D3AC" stroke-width="1"/>'
    g += f'<path d="M1,1.5L{f(w * 0.5)},{f(h * 0.60)}L{f(w - 1)},1.5Z" fill="#F3E9D8" stroke="#E2CDA2" stroke-width="1" stroke-linejoin="round"/>'
    s = h * 0.17
    g += f'<g transform="translate({f(w * 0.5)} {f(h * 0.56)})"><path d="M0,{f(s * 0.95)}C{f(-s * 1.35)},{f(-s * 0.05)} {f(-s * 0.62)},{f(-s * 1.05)} 0,{f(-s * 0.32)}C{f(s * 0.62)},{f(-s * 1.05)} {f(s * 1.35)},{f(-s * 0.05)} 0,{f(s * 0.95)}Z" fill="#E8434A"/></g>'
    return g + "</g>"


def testata_regalo(righe=TITOLO_00, nome="testata_00", h=410):
    """Testata della 00 nello stile della landing /natale-2026: notte blu, luminarie, palline appese,
    ultima riga del titolo in oro corsivo, e sotto la scena dell'offerta: il regalo con il cartellino
    «Per tutto, grazie.», la busta della lettera di auguri e l'albero con la stella."""
    w = 568
    rng = random.Random(26)
    s = ""
    s += """<linearGradient id="cielo-r" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#001A3D"/><stop offset=".5" stop-color="#002552"/><stop offset="1" stop-color="#0B3F86"/></linearGradient>
<linearGradient id="scatola-r" x1="0" x2="1"><stop offset="0" stop-color="#EE4A50"/><stop offset=".6" stop-color="#D2303A"/><stop offset="1" stop-color="#A51D24"/></linearGradient>
<linearGradient id="coperchio-r" x1="0" x2="1"><stop offset="0" stop-color="#F66066"/><stop offset=".6" stop-color="#DF3A42"/><stop offset="1" stop-color="#B3222A"/></linearGradient>
<linearGradient id="carta-r" x1="0" x2="1" y1="0" y2="1"><stop offset="0" stop-color="#FFFDF8"/><stop offset="1" stop-color="#F3E9D8"/></linearGradient>"""
    s += f'<rect width="{w}" height="{h}" fill="url(#cielo-r)"/>'
    # aurora, come nella landing
    s += '<ellipse cx="120" cy="150" rx="190" ry="70" fill="#72FA93" opacity=".10" filter="url(#sfoca30)"/>'
    s += '<ellipse cx="460" cy="120" rx="170" ry="60" fill="#38BDF8" opacity=".12" filter="url(#sfoca30)"/>'
    # stelle
    for _ in range(80):
        x, y = rng.uniform(0, w), rng.uniform(0, 300)
        s += f'<circle cx="{f(x)}" cy="{f(y)}" r="{rng.choice([0.6, 0.8, 1.0, 1.3]):.1f}" fill="#FFFFFF" opacity="{rng.uniform(0.2, 0.8):.2f}"/>'
    for x, y, r, col in [(74, 84, 6, "#FFFFFF"), (500, 208, 6, ORO), (40, 232, 5, ORO), (284, 50, 4, "#FFFFFF"), (538, 250, 4, "#FFFFFF")]:
        s += stella(x, y, r, col, 0.9)

    # colline lontane e abeti in controluce
    s += '<path d="M-10,352Q130,312 290,338T578,322L578,420L-10,420Z" fill="#0A2F6B"/>'
    for x, b, hh in [(222, 338, 30), (244, 340, 40), (452, 334, 34), (476, 332, 46), (548, 330, 36), (18, 344, 34)]:
        s += abete(x, b, hh, hh * 0.56, piani=3, grad="g-abete-lontano", neve=False)
    # luce calda dietro il regalo
    s += '<ellipse cx="318" cy="322" rx="150" ry="64" fill="#FFD27A" opacity=".20" filter="url(#sfoca30)"/>'
    # neve
    s += '<path d="M-10,372Q140,346 300,364T578,356L578,420L-10,420Z" fill="url(#g-neve)"/>'

    # albero con la stella, a sinistra
    s += '<ellipse cx="106" cy="382" rx="70" ry="8" fill="#7FA6DC" opacity=".5" filter="url(#sfoca4)"/>'
    s += albero_landing(106, 384, 168, 124)
    s += pacchetto(44, 390, 38, 28, "#E5AC4A", nastro="url(#g-fiocco)")
    s += pacchetto(170, 392, 34, 26, "#1E7B5C")

    # il regalo grande
    bx, base, k = 318, 392, 1.0
    s += f'<ellipse cx="{bx}" cy="{base - 2}" rx="78" ry="9" fill="#5F86C2" opacity=".55" filter="url(#sfoca4)"/>'
    s += f'<g transform="translate({bx - 100 * k} {base - 172 * k}) scale({k})">'
    s += '<rect x="44" y="92" width="112" height="80" rx="7" fill="url(#scatola-r)"/>'
    for x, y in [(60, 112), (76, 142), (62, 160), (132, 116), (144, 146), (124, 160), (82, 104), (140, 100)]:
        s += stella(x, y, 4, "#FFFFFF", 0.28)
    s += '<rect x="44" y="92" width="112" height="12" fill="#7C1118" opacity=".35"/>'
    s += '<rect x="88" y="92" width="24" height="80" fill="url(#g-oro)"/>'
    s += '<rect x="36" y="68" width="128" height="30" rx="7" fill="url(#coperchio-r)"/>'
    s += '<rect x="86" y="68" width="28" height="30" fill="url(#g-oro)"/>'
    s += '<rect x="40" y="71" width="120" height="3" rx="1.5" fill="#FFFFFF" opacity=".28"/>'
    s += fiocco(100, 62, 1.2, oro=True)
    s += "</g>"
    # la busta della lettera, appoggiata al regalo
    s += busta(214, 340, 62, 42, rot=-9)

    # cartellino del regalo, come quello della landing
    tx, ty = 404, 262
    s += f'<path d="M{bx + 6},{base - 110}Q{tx - 22},{ty + 4} {tx + 14},{ty + 30}" stroke="#E5AC4A" stroke-width="1.5" fill="none"/>'
    s += f'<g transform="translate({tx} {ty}) rotate(-6)" filter="url(#ombra)">'
    s += '<path d="M14,0H140Q148,0 148,8V54Q148,62 140,62H14L0,31Z" fill="url(#carta-r)" stroke="#E6D3AC" stroke-width="1"/>'
    s += '<path d="M17,5H139Q143,5 143,9V53Q143,57 139,57H17L6,31Z" fill="none" stroke="#E5AC4A" stroke-width="1" stroke-dasharray="2 3" opacity=".8"/>'
    s += '<circle cx="17" cy="31" r="5" fill="#002552"/><circle cx="17" cy="31" r="5" fill="none" stroke="#E5AC4A" stroke-width="2"/>'
    s += '<text x="34" y="25" font-family="Caveat, cursive" font-weight="700" font-size="21" fill="#E8434A">Per tutto,</text>'
    s += '<text x="33" y="50" font-family="Fraunces, Georgia, serif" font-style="italic" font-weight="600" font-size="27" letter-spacing="-0.5" fill="#002552">grazie.</text>'
    s += "</g>"
    s += pacchetto(520, 392, 40, 30, "#1D4C93", nastro="url(#g-oro)")
    for x, y, r, col in [(256, 300, 7, ORO), (392, 356, 6, ORO), (240, 262, 4, "#FFFFFF"), (372, 246, 5, ORO)]:
        s += stella(x, y, r, col, 0.95)
    # neve in primo piano
    s += '<path d="M-10,398Q170,384 340,396T578,390L578,420L-10,420Z" fill="#FFFFFF"/>'

    # luminarie in alto
    fili = [((-10, 2), (142, 66), (284, 8)), ((284, 8), (426, 66), (578, 2))]
    for p0, p1, p2 in fili:
        s += f'<path d="M{p0[0]},{p0[1]}Q{p1[0]},{p1[1]} {p2[0]},{p2[1]}" stroke="#2D5A4A" stroke-width="1.5" fill="none"/>'
    colori = ["#FFD27A", "#E8434A", MENTA, "#FFFFFF", "#38BDF8"]
    i = 0
    for p0, p1, p2 in fili:
        for q in range(1, 10):
            x, y, a = bez(p0, p1, p2, q / 10)
            col = colori[i % len(colori)]
            i += 1
            s += f'<circle cx="{f(x)}" cy="{f(y + 9)}" r="12" fill="{col}" opacity=".5" filter="url(#sfoca4)"/>'
            s += f'<rect x="{f(x - 2.2)}" y="{f(y - 0.5)}" width="4.4" height="4.6" rx="1" fill="#2B426E"/>'
            s += f'<ellipse cx="{f(x)}" cy="{f(y + 9.5)}" rx="4.2" ry="6" fill="{col}"/><ellipse cx="{f(x - 1.3)}" cy="{f(y + 7.5)}" rx="1.2" ry="2.2" fill="#FFFFFF" opacity=".8"/>'
    # palline appese, ai lati del titolo
    s += pallina(30, 132, 13, "rosso", filo_da=14, alone="#E8434A")
    s += pallina(540, 150, 11, "oro", filo_da=12, alone="#FFD27A")
    s += pallina(512, 92, 8, "menta", filo_da=22)
    # neve che cade
    for _ in range(40):
        x, y, r = rng.uniform(0, w), rng.uniform(40, h - 40), rng.choice([1.4, 1.8, 2.2, 2.8, 3.4])
        filtro = ' filter="url(#sfoca2)"' if r > 2.5 else ""
        s += f'<circle cx="{f(x)}" cy="{f(y)}" r="{r}" fill="#FFFFFF" opacity="{rng.uniform(0.4, 0.9):.2f}"{filtro}/>'

    # titolo: le prime righe bianche, l'ultima in oro corsivo come nella landing
    ombra_b = "0 2px 0 rgba(0,26,61,.7), 0 10px 24px rgba(0,15,43,.65)"
    testo = f'<div style="position:absolute;left:0;top:64px;width:{w}px;text-align:center;">'
    for riga, colore, *resto in righe:
        if colore == "bianco":
            testo += (f'<div style="font-size:31px;line-height:35px;font-weight:900;letter-spacing:-1.1px;white-space:nowrap;'
                      f'color:#F6F7FA;text-shadow:{ombra_b};">{riga}</div>')
        else:
            testo += (f'<div style="margin-top:2px;font-family:Fraunces,Georgia,serif;font-style:italic;font-weight:600;font-size:66px;line-height:72px;'
                      f'letter-spacing:-1px;white-space:nowrap;color:#FFD27A;'
                      f'text-shadow:0 2px 0 rgba(120,74,8,.55), 0 0 34px rgba(255,210,122,.38), 0 12px 26px rgba(0,15,43,.6);">{riga}</div>')
    testo += "</div>"
    scatta(nome, w, h, svg(w, h, s) + testo, jpg=True)


TITOLO_01 = (("Il regalo per chi", "bianco"), ("si è preso cura di te", "bianco"), ("tutta la vita.", "oro"))


def busta_aperta(x, y, w, h, rot=0, scritta="Auguri"):
    """Busta aperta con la lettera che esce: la lettera di auguri che accompagna il regalo."""
    g = f'<g transform="translate({f(x)} {f(y)}) rotate({rot})" filter="url(#ombra)">'
    g += f'<rect x="0" y="0" width="{f(w)}" height="{f(h)}" rx="3.5" fill="#EFE2C8" stroke="#E0CBA0" stroke-width="1"/>'
    g += f'<path d="M0,1L{f(w * 0.5)},{f(-h * 0.56)}L{f(w)},1Z" fill="#F3E9D8" stroke="#E0CBA0" stroke-width="1" stroke-linejoin="round"/>'
    # il foglio
    fx, fy, fw, fh = w * 0.12, -h * 0.66, w * 0.76, h * 1.3
    g += f'<rect x="{f(fx)}" y="{f(fy)}" width="{f(fw)}" height="{f(fh)}" rx="2.5" fill="#FFFFFF" stroke="#E6D3AC" stroke-width="1"/>'
    g += f'<text x="{f(w * 0.5)}" y="{f(fy + fh * 0.24)}" text-anchor="middle" font-family="Caveat, cursive" font-weight="700" font-size="{f(h * 0.30)}" fill="#E8434A">{scritta}</text>'
    for i in range(3):
        ly = fy + fh * (0.34 + i * 0.09)
        g += f'<rect x="{f(fx + fw * 0.14)}" y="{f(ly)}" width="{f(fw * (0.72 if i < 2 else 0.46))}" height="{f(max(1.6, h * 0.035))}" rx="1" fill="#C9D8EC"/>'
    # la tasca davanti
    g += f'<path d="M0,0L{f(w * 0.5)},{f(h * 0.56)}L{f(w)},0V{f(h - 3.5)}Q{f(w)},{f(h)} {f(w - 3.5)},{f(h)}H3.5Q0,{f(h)} 0,{f(h - 3.5)}Z" fill="#FBF6EE" stroke="#E6D3AC" stroke-width="1" stroke-linejoin="round"/>'
    g += f'<path d="M1,{f(h - 1)}L{f(w * 0.5)},{f(h * 0.50)}L{f(w - 1)},{f(h - 1)}" fill="none" stroke="#E6D3AC" stroke-width="1"/>'
    s = h * 0.13
    g += f'<g transform="translate({f(w * 0.5)} {f(h * 0.60)})"><path d="M0,{f(s * 0.95)}C{f(-s * 1.35)},{f(-s * 0.05)} {f(-s * 0.62)},{f(-s * 1.05)} 0,{f(-s * 0.32)}C{f(s * 0.62)},{f(-s * 1.05)} {f(s * 1.35)},{f(-s * 0.05)} 0,{f(s * 0.95)}Z" fill="#E8434A"/></g>'
    return g + "</g>"


def testata_offerta(righe=TITOLO_01, nome="testata_01", h=410):
    """Testata della 01 (l'email dell'offerta), nello stile della landing /natale-2026: il titolo della landing,
    e sotto il biglietto del regalo («4 trattamenti») con il fiocco, la lettera di auguri e l'albero con la stella."""
    w = 568
    rng = random.Random(41)
    s = ""
    s += """<linearGradient id="cielo-r" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#001A3D"/><stop offset=".5" stop-color="#002552"/><stop offset="1" stop-color="#0B3F86"/></linearGradient>
<linearGradient id="carta-r" x1="0" x2="1" y1="0" y2="1"><stop offset="0" stop-color="#FFFDF8"/><stop offset="1" stop-color="#F3E9D8"/></linearGradient>"""
    s += f'<rect width="{w}" height="{h}" fill="url(#cielo-r)"/>'
    s += '<ellipse cx="450" cy="150" rx="190" ry="70" fill="#72FA93" opacity=".10" filter="url(#sfoca30)"/>'
    s += '<ellipse cx="110" cy="120" rx="170" ry="60" fill="#38BDF8" opacity=".12" filter="url(#sfoca30)"/>'
    for _ in range(80):
        x, y = rng.uniform(0, w), rng.uniform(0, 300)
        s += f'<circle cx="{f(x)}" cy="{f(y)}" r="{rng.choice([0.6, 0.8, 1.0, 1.3]):.1f}" fill="#FFFFFF" opacity="{rng.uniform(0.2, 0.8):.2f}"/>'
    for x, y, r, col in [(498, 196, 6, ORO), (60, 214, 6, "#FFFFFF"), (284, 50, 4, "#FFFFFF"), (30, 262, 4, ORO), (430, 232, 4, "#FFFFFF")]:
        s += stella(x, y, r, col, 0.9)
    # luna, come nella landing
    s += '<circle cx="62" cy="112" r="40" fill="#FFF3C9" opacity=".20" filter="url(#sfoca8)"/>'
    s += '<circle cx="62" cy="112" r="20" fill="#FFF6DA"/><circle cx="55" cy="107" r="3.8" fill="#F0E2B4" opacity=".8"/><circle cx="69" cy="119" r="2.6" fill="#F0E2B4" opacity=".8"/><circle cx="67" cy="105" r="1.8" fill="#F0E2B4" opacity=".7"/>'

    # colline lontane, abeti in controluce, neve
    s += '<path d="M-10,340Q150,320 300,340T578,350L578,420L-10,420Z" fill="#0A2F6B"/>'
    for x, b, hh in [(24, 342, 40), (48, 344, 30), (318, 338, 32), (340, 340, 42), (398, 342, 30), (556, 344, 36)]:
        s += abete(x, b, hh, hh * 0.56, piani=3, grad="g-abete-lontano", neve=False)
    s += '<ellipse cx="240" cy="312" rx="170" ry="62" fill="#FFD27A" opacity=".20" filter="url(#sfoca30)"/>'
    s += '<path d="M-10,366Q150,352 300,366T578,370L578,420L-10,420Z" fill="url(#g-neve)"/>'

    # albero con la stella, a destra
    s += '<ellipse cx="476" cy="382" rx="64" ry="8" fill="#7FA6DC" opacity=".5" filter="url(#sfoca4)"/>'
    s += albero_landing(476, 384, 158, 114)
    s += pacchetto(408, 392, 36, 27, "#C8242B")
    s += pacchetto(540, 392, 34, 26, "#E5AC4A", nastro="url(#g-fiocco)")

    # la lettera di auguri, a sinistra
    s += busta_aperta(34, 322, 86, 56, rot=-7)

    # il biglietto del regalo, come il cartellino della landing
    tx, ty = 130, 252
    s += f'<g transform="translate({tx} {ty}) rotate(-4)" filter="url(#ombra)">'
    s += '<path d="M22,0H264Q274,0 274,10V108Q274,118 264,118H22L0,59Z" fill="url(#carta-r)" stroke="#E6D3AC" stroke-width="1"/>'
    s += '<path d="M26,6H262Q268,6 268,12V106Q268,112 262,112H26L8,59Z" fill="none" stroke="#E5AC4A" stroke-width="1.1" stroke-dasharray="2.5 3.5" opacity=".85"/>'
    s += '<circle cx="24" cy="59" r="6" fill="#002552"/><circle cx="24" cy="59" r="6" fill="none" stroke="#E5AC4A" stroke-width="2.2"/>'
    s += '<text x="156" y="28" text-anchor="middle" font-family="Caveat, cursive" font-weight="700" font-size="21" fill="#E8434A">Il regalo di Natale</text>'
    s += '<text x="154" y="62" text-anchor="middle" font-family="Fraunces, Georgia, serif" font-style="italic" font-weight="600" font-size="33" letter-spacing="-0.8" fill="#002552">4 trattamenti</text>'
    s += '<text x="156" y="85" text-anchor="middle" font-family="Caveat, cursive" font-weight="700" font-size="21" fill="#1D4C93">per genitori, nonni</text><text x="156" y="105" text-anchor="middle" font-family="Caveat, cursive" font-weight="700" font-size="21" fill="#1D4C93">e persone care</text>'
    s += "</g>"
    s += fiocco(tx + 20, ty + 57, 0.52, oro=True)
    for x, y, r, col in [(132, 252, 6, ORO), (418, 300, 7, ORO), (300, 250, 4, "#FFFFFF"), (20, 306, 5, ORO)]:
        s += stella(x, y, r, col, 0.95)
    s += '<path d="M-10,398Q170,386 340,396T578,392L578,420L-10,420Z" fill="#FFFFFF"/>'

    # luminarie in alto
    fili = [((-10, 2), (142, 66), (284, 8)), ((284, 8), (426, 66), (578, 2))]
    for p0, p1, p2 in fili:
        s += f'<path d="M{p0[0]},{p0[1]}Q{p1[0]},{p1[1]} {p2[0]},{p2[1]}" stroke="#2D5A4A" stroke-width="1.5" fill="none"/>'
    colori = [MENTA, "#FFD27A", "#38BDF8", "#E8434A", "#FFFFFF"]
    i = 0
    for p0, p1, p2 in fili:
        for q in range(1, 10):
            x, y, a = bez(p0, p1, p2, q / 10)
            col = colori[i % len(colori)]
            i += 1
            s += f'<circle cx="{f(x)}" cy="{f(y + 9)}" r="12" fill="{col}" opacity=".5" filter="url(#sfoca4)"/>'
            s += f'<rect x="{f(x - 2.2)}" y="{f(y - 0.5)}" width="4.4" height="4.6" rx="1" fill="#2B426E"/>'
            s += f'<ellipse cx="{f(x)}" cy="{f(y + 9.5)}" rx="4.2" ry="6" fill="{col}"/><ellipse cx="{f(x - 1.3)}" cy="{f(y + 7.5)}" rx="1.2" ry="2.2" fill="#FFFFFF" opacity=".8"/>'
    # palline appese, a destra del titolo
    s += pallina(538, 134, 12, "oro", filo_da=12, alone="#FFD27A")
    s += pallina(506, 88, 8, "rosso", filo_da=24)
    for _ in range(40):
        x, y, r = rng.uniform(0, w), rng.uniform(40, h - 40), rng.choice([1.4, 1.8, 2.2, 2.8, 3.4])
        filtro = ' filter="url(#sfoca2)"' if r > 2.5 else ""
        s += f'<circle cx="{f(x)}" cy="{f(y)}" r="{r}" fill="#FFFFFF" opacity="{rng.uniform(0.4, 0.9):.2f}"{filtro}/>'

    ombra_b = "0 2px 0 rgba(0,26,61,.7), 0 10px 24px rgba(0,15,43,.65)"
    testo = f'<div style="position:absolute;left:0;top:64px;width:{w}px;text-align:center;">'
    for riga, colore, *resto in righe:
        if colore == "bianco":
            testo += (f'<div style="font-size:33px;line-height:37px;font-weight:900;letter-spacing:-1.2px;white-space:nowrap;'
                      f'color:#F6F7FA;text-shadow:{ombra_b};">{riga}</div>')
        else:
            testo += (f'<div style="margin-top:1px;font-family:Fraunces,Georgia,serif;font-style:italic;font-weight:600;font-size:64px;line-height:70px;'
                      f'letter-spacing:-1px;white-space:nowrap;color:#FFD27A;'
                      f'text-shadow:0 2px 0 rgba(120,74,8,.55), 0 0 34px rgba(255,210,122,.38), 0 12px 26px rgba(0,15,43,.6);">{riga}</div>')
    testo += "</div>"
    scatta(nome, w, h, svg(w, h, s) + testo, jpg=True)


def lettera_01():
    """La lettera di auguri (card della lettera, email 01): busta aperta con il foglio, stelline e agrifoglio."""
    w, h = 200, 180
    s = '<ellipse cx="100" cy="166" rx="66" ry="8" fill="#B98A2E" opacity=".22" filter="url(#sfoca4)"/>'
    s += busta_aperta(28, 84, 144, 80, rot=-4)
    s += agrifoglio(150, 150, 0.62, rot=-10)
    for x, y, r, col in [(22, 46, 8, ORO), (182, 60, 7, ORO), (176, 22, 5, ROSSO), (14, 110, 5, MENTA), (40, 16, 4, ORO)]:
        s += stella(x, y, r, col, 0.95)
    scatta("lettera_01", w, h, svg(w, h, s), colori=255)


def icone_01():
    """Le tre icone di «Cosa può aiutarli a fare» (email 01): linea crema, sfondo trasparente."""
    w = h = 44
    st = f'stroke="#FFF8E8" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" fill="none"'
    pieno = 'fill="#FFF8E8"'
    # i passi: muoversi con più libertà
    scatta("icona_01_passi", w, h, svg(w, h, f'<ellipse cx="15" cy="25" rx="5.6" ry="8" transform="rotate(-8 15 25)" {pieno}/><circle cx="16.4" cy="38.4" r="3.6" {pieno}/>'
                                             f'<ellipse cx="29.5" cy="12.5" rx="5.6" ry="8" transform="rotate(8 29.5 12.5)" {pieno}/><circle cx="28" cy="26" r="3.6" {pieno}/>'))
    # la mano: fare da sé i gesti di ogni giorno
    scatta("icona_01_gesti", w, h, svg(w, h, '<path d="M14,25V14a2.7,2.7 0 0 1 5.4,0V21V9.5a2.7,2.7 0 0 1 5.4,0V21V11a2.7,2.7 0 0 1 5.4,0V22V15.5a2.7,2.7 0 0 1 5.4,0V28'
                                             f'Q35.6,39 25,39H23Q17,39 13.5,34L7.2,25.6a2.8,2.8 0 0 1 4.4,-3.4Z" {st}/>'))
    # il cuore: esserci nei momenti di famiglia
    scatta("icona_01_cuore", w, h, svg(w, h, f'<path d="M22,37C6,26 5,15 10.5,10.5C15,7 20,8.6 22,13C24,8.6 29,7 33.5,10.5C39,15 38,26 22,37Z" {st}/>'))


def regalo():
    """Pacchetto regalo rosso con nastro e fiocco d'oro."""
    w, h = 200, 190
    s = ""
    s += '<ellipse cx="100" cy="172" rx="62" ry="9" fill="#B98A2E" opacity=".28" filter="url(#sfoca4)"/>'
    s += """<linearGradient id="scatola" x1="0" x2="1"><stop offset="0" stop-color="#EE4A50"/><stop offset=".6" stop-color="#D2303A"/><stop offset="1" stop-color="#A51D24"/></linearGradient>
<linearGradient id="coperchio" x1="0" x2="1"><stop offset="0" stop-color="#F66066"/><stop offset=".6" stop-color="#DF3A42"/><stop offset="1" stop-color="#B3222A"/></linearGradient>"""
    s += '<rect x="48" y="92" width="104" height="80" rx="7" fill="url(#scatola)"/>'
    for x, y in [(62, 112), (78, 140), (64, 158), (128, 116), (140, 146), (122, 160), (86, 104), (136, 100)]:
        s += stella(x, y, 4, "#FFFFFF", 0.28)
    s += '<rect x="48" y="92" width="104" height="12" fill="#7C1118" opacity=".35"/>'
    s += '<rect x="88" y="92" width="24" height="80" fill="url(#g-oro)"/>'
    s += '<rect x="40" y="70" width="120" height="28" rx="7" fill="url(#coperchio)"/>'
    s += '<rect x="86" y="70" width="28" height="28" fill="url(#g-oro)"/>'
    s += '<rect x="44" y="73" width="112" height="3" rx="1.5" fill="#FFFFFF" opacity=".28"/>'
    s += fiocco(100, 64, 1.05, oro=True)
    for x, y, r, col in [(28, 60, 9, ORO), (172, 48, 7, ORO), (180, 112, 6, MENTA), (22, 124, 5, MENTA), (150, 22, 5, ORO), (50, 26, 4, ROSSO)]:
        s += stella(x, y, r, col, 0.95)
    scatta("regalo", w, h, svg(w, h, s), colori=255)


def quattro_00():
    """Le quattro email della 00, senza date e senza titoli: quattro buste con il sigillo numerato.

    La prima ha il cartellino «DOMANI», l'ultima il fiocco d'oro del regalo. Su bianco, trasparente.
    """
    w, h = 440, 132
    s = """<radialGradient id="b-abete" cx="35%" cy="30%" r="75%"><stop offset="0" stop-color="#9BE8C0"/><stop offset=".35" stop-color="#1E8A62"/><stop offset="1" stop-color="#0A3A2E"/></radialGradient>
<linearGradient id="carta" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#FFFEF8"/><stop offset="1" stop-color="#FBE9BF"/></linearGradient>
<linearGradient id="aletta" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#FFF6DC"/><stop offset="1" stop-color="#F4D58E"/></linearGradient>"""
    centri, bw, bh, top = (58, 166, 274, 382), 84, 58, 52
    # il filo tratteggiato che le unisce
    for a, b in zip(centri, centri[1:]):
        s += f'<path d="M{a + bw / 2 + 7},{top + bh / 2}H{b - bw / 2 - 7}" stroke="#E0A93A" stroke-width="1.6" stroke-linecap="round" stroke-dasharray="1 6"/>'
    sigilli = (("rosso", "#FFFFFF"), ("abete", "#FFFFFF"), ("notte", "#FFFFFF"), ("oro", NOTTE))
    for k, cx in enumerate(centri):
        x0, x1, y0, y1 = cx - bw / 2, cx + bw / 2, top, top + bh
        s += f'<ellipse cx="{cx}" cy="{y1 + 5}" rx="{bw * 0.44}" ry="5" fill="#B98A2E" opacity=".26" filter="url(#sfoca4)"/>'
        s += f'<rect x="{x0}" y="{y0}" width="{bw}" height="{bh}" rx="7" fill="url(#carta)" stroke="#E0A93A" stroke-width="1.5"/>'
        s += f'<path d="M{x0 + 3},{y1 - 3}L{cx - 9},{y0 + bh * 0.56}M{x1 - 3},{y1 - 3}L{cx + 9},{y0 + bh * 0.56}" stroke="#E7BE66" stroke-width="1.2" stroke-linecap="round"/>'
        s += f'<path d="M{x0 + 2},{y0 + 5}Q{x0 + 2},{y0 + 1} {x0 + 7},{y0 + 1}H{x1 - 7}Q{x1 - 2},{y0 + 1} {x1 - 2},{y0 + 5}L{cx + 4},{y0 + bh * 0.60}Q{cx},{y0 + bh * 0.66} {cx - 4},{y0 + bh * 0.60}Z" fill="url(#aletta)" stroke="#E0A93A" stroke-width="1.3" stroke-linejoin="round"/>'
        if k == 3:  # il nastro d'oro del regalo
            s += f'<rect x="{cx - 5}" y="{y0}" width="10" height="{bh}" fill="url(#g-oro)" opacity=".95"/>'
            s += fiocco(cx, y0 - 3, 0.5, oro=True)
        col, ink = sigilli[k]
        sy = y0 + bh * (0.66 if k == 3 else 0.60)
        s += f'<circle cx="{cx}" cy="{sy + 2}" r="17" fill="{NOTTE}" opacity=".22" filter="url(#sfoca2)"/>'
        s += f'<circle cx="{cx}" cy="{sy}" r="16.5" fill="url(#b-{col})"/>'
        s += f'<ellipse cx="{cx - 8}" cy="{sy - 10}" rx="3.6" ry="1.8" transform="rotate(-32 {cx - 8} {sy - 10})" fill="#FFFFFF" opacity=".6"/>'
        s += f'<text x="{cx}" y="{sy + 7}" text-anchor="middle" font-family="Montserrat, Arial, sans-serif" font-size="20" font-weight="900" fill="{ink}">{k + 1}</text>'
    # la prima: il cartellino «DOMANI»
    cx = centri[0]
    s += f'<path d="M{cx},{top - 12}V{top + 3}" stroke="#D9A93F" stroke-width="1.2"/>'
    s += f'<rect x="{cx - 50}" y="8" width="100" height="30" rx="15" fill="url(#g-fiocco)" filter="url(#ombra)"/>'
    s += f'<rect x="{cx - 44}" y="11" width="88" height="3" rx="1.5" fill="#FFFFFF" opacity=".3"/>'
    s += f'<text x="{cx + 1}" y="29.5" text-anchor="middle" font-family="Montserrat, Arial, sans-serif" font-size="17" font-weight="900" letter-spacing="2" fill="#FFFFFF">DOMANI</text>'
    # l'ultima: il fiocco d'oro
    # un rametto di agrifoglio e qualche stella
    s += agrifoglio(centri[1] + bw / 2 - 6, top + 4, 0.46, rot=18)
    s += agrifoglio(centri[2] - bw / 2 + 6, top + 4, 0.46, rot=-18)
    for x, y, r, col in ((128, 22, 6, ORO), (220, 16, 7, ORO), (198, 36, 3.5, MENTA), (244, 34, 3.5, ROSSO), (328, 20, 6, ORO), (428, 30, 5, MENTA), (14, 60, 4, MENTA), (112, 122, 3.5, ROSSO), (220, 124, 4, ORO), (328, 122, 3.5, MENTA)):
        s += stella(x, y, r, col, 0.95)
    scatta("quattro_00", w, h, svg(w, h, s), colori=255)


def rametto():
    """Rametto di agrifoglio per la firma."""
    w, h = 96, 76
    s = agrifoglio(48, 46, 1.25)
    scatta("agrifoglio", w, h, svg(w, h, s), colori=128)


def divisore():
    """Rametti di abete con agrifoglio al centro: divisore tra le sezioni (su bianco)."""
    w, h = 518, 60
    rng = random.Random(3)
    s = ""
    s += ghirlanda([((96, 30), (160, 38), (236, 31))], rng, spessore=0.62, passo_luci=30, bacche=False)
    s += ghirlanda([((422, 30), (358, 38), (282, 31))], rng, spessore=0.62, passo_luci=30, bacche=False)
    s += '<path d="M20,31H84M434,31H498" stroke="#E0A93A" stroke-width="1.4" stroke-linecap="round" stroke-dasharray="1 7"/>'
    s += agrifoglio(259, 34, 1.0)
    scatta("divisore", w, h, svg(w, h, s), colori=255)


def luminarie():
    """Filo di luci colorate per la card della domanda (su blu notte, sfondo trasparente)."""
    w, h = 518, 74
    s = ""
    fili = [((-6, 2), (130, 62), (259, 6)), ((259, 6), (388, 62), (524, 2))]
    colori = ["#FFD36B", "#FF6B6B", MENTA, "#FFFFFF", "#7CC8FF"]
    i = 0
    for p0, p1, p2 in fili:
        s += f'<path d="M{p0[0]},{p0[1]}Q{p1[0]},{p1[1]} {p2[0]},{p2[1]}" stroke="#5C7BB0" stroke-width="1.4" fill="none"/>'
    for p0, p1, p2 in fili:
        for k in range(1, 9):
            x, y, a = bez(p0, p1, p2, k / 9)
            col = colori[i % len(colori)]
            i += 1
            s += f'<circle cx="{f(x)}" cy="{f(y + 9)}" r="12" fill="{col}" opacity=".5" filter="url(#sfoca4)"/>'
            s += f'<rect x="{f(x - 2.2)}" y="{f(y - 0.5)}" width="4.4" height="4.6" rx="1" fill="#33507F"/>'
            s += f'<ellipse cx="{f(x)}" cy="{f(y + 9.5)}" rx="4.4" ry="6.2" fill="{col}"/><ellipse cx="{f(x - 1.3)}" cy="{f(y + 7.5)}" rx="1.2" ry="2.2" fill="#FFFFFF" opacity=".8"/>'
    scatta("luminarie", w, h, svg(w, h, s))


def bosco():
    """Bosco innevato in fondo alla card (su bianco)."""
    w, h = 598, 170
    rng = random.Random(5)
    s = """<linearGradient id="cielo-b" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".75" stop-color="#DCE8F7"/><stop offset="1" stop-color="#CFE0F4"/></linearGradient>"""
    s += f'<rect width="{w}" height="{h}" fill="url(#cielo-b)"/>'
    for _ in range(60):
        x, y, r = rng.uniform(0, w), rng.uniform(0, 120), rng.choice([1.4, 1.8, 2.3, 2.9])
        s += f'<circle cx="{f(x)}" cy="{f(y)}" r="{r}" fill="#BCD0EA" opacity="{rng.uniform(0.5, 1):.2f}"/>'
    for x, y, r in [(60, 34, 9), (300, 22, 8), (536, 40, 9), (182, 52, 6), (430, 58, 6)]:
        s += fiocco_neve(x, y, r, colore="#9DB8DD", op=0.9, larg=1.2)
    s += '<path d="M-10,128Q150,84 300,116T610,104L610,180L-10,180Z" fill="#E3EDF9"/>'
    for x, b, hh in [(96, 116, 46), (150, 108, 62), (248, 118, 40), (352, 118, 50), (446, 110, 64), (506, 112, 44), (28, 124, 38), (574, 110, 42)]:
        s += abete(x, b, hh, hh * 0.6, piani=3, grad="g-abete-lontano", neve=True)
    s += casa(282, 122, 44, 24, 18, muro="#213C72", finestre=2)
    s += '<path d="M-10,150Q140,112 300,140T610,128L610,180L-10,180Z" fill="#CFE0F4"/>'
    s += abete(64, 160, 92, 58, piani=4, luci=2, rng=rng, punta=True)
    s += abete(196, 158, 64, 42, piani=4)
    s += abete(398, 160, 74, 48, piani=4)
    s += abete(534, 162, 96, 60, piani=4, luci=2, rng=rng, punta=True)
    s += abete(126, 170, 44, 30, piani=3)
    s += abete(470, 172, 46, 30, piani=3)
    s += '<path d="M-10,166Q160,142 320,162T610,152L610,180L-10,180Z" fill="#EEF4FB"/>'
    scatta("bosco", w, h, svg(w, h, s), jpg=True)


def stellina_01():
    """La stellina d'oro degli elenchi (email 01)."""
    w = h = 26
    s = '<circle cx="13" cy="13.5" r="9" fill="#FFD36B" opacity=".5" filter="url(#sfoca2)"/>' + stella5(13, 14, 10.5)
    scatta("stellina", w, h, svg(w, h, s))


# ---------------------------------------------------------------- email 01 (v2): il Natale in casa
# Ogni email ha le sue illustrazioni. La 00 è la notte innevata fuori; la 01 è dentro casa:
# il salotto con il camino, le stelle appese, il paese con le finestre accese.

def calza(x, y, s=1.0, colore="url(#g-fiocco)"):
    """Calza di Natale appesa."""
    g = f'<g transform="translate({f(x)} {f(y)}) scale({s})">'
    g += '<line x1="0" y1="-4" x2="0" y2="-13" stroke="#D9A93F" stroke-width="1.3"/>'
    g += f'<path d="M-8,0H8V24Q8,29 13,32L20,36Q27,40 24,47Q21,53 12,52H-2Q-10,52 -9,42Z" fill="{colore}"/>'
    g += '<path d="M12,52Q21,53 24,47Q26,42 21,38Q20,47 12,52Z" fill="#FFFFFF" opacity=".9"/>'
    g += '<path d="M-9,42Q-10,52 -2,52Q-8,49 -9,42Z" fill="#FFFFFF" opacity=".55"/>'
    g += '<rect x="-10" y="-5" width="20" height="11" rx="3.5" fill="#FFFFFF"/>'
    g += '<rect x="-10" y="2" width="20" height="4" rx="2" fill="#C9DCF3" opacity=".7"/>'
    return g + "</g>"


def pacchetto(x, base, w, h, colore, nastro="url(#g-oro)"):
    """Pacchetto regalo piccolo, da mettere sotto l'albero."""
    out = f'<rect x="{f(x - w / 2)}" y="{f(base - h)}" width="{f(w)}" height="{f(h)}" rx="2.5" fill="{colore}"/>'
    out += f'<rect x="{f(x - w / 2)}" y="{f(base - h)}" width="{f(w)}" height="{f(h * 0.2)}" fill="#FFFFFF" opacity=".16"/>'
    out += f'<rect x="{f(x - w * 0.09)}" y="{f(base - h)}" width="{f(w * 0.18)}" height="{f(h)}" fill="{nastro}"/>'
    out += fiocco(x, base - h - 1, w / 150)
    return out


def pendenti(w, lunghezze, rng, neve="#7FA6DC"):
    """Stelle, fiocchi di neve e palline appesi a fili d'oro: disegno piatto, a tinte piene."""
    out = ""
    tipi = ["stella", "pallina", "fiocco"]
    tinte = [ROSSO, "#1E7B5C", NOTTE, ROSSO]
    for i, (x, lung) in enumerate(lunghezze):
        tipo = tipi[i % 3]
        out += f'<line x1="{f(x)}" y1="-2" x2="{f(x)}" y2="{f(lung)}" stroke="#D9A93F" stroke-width="1.2"/>'
        if tipo == "stella":
            r = rng.choice([9, 11, 12])
            out += stella5(x, lung + r, r, fill=ORO)
        elif tipo == "fiocco":
            r = rng.choice([9, 11])
            out += fiocco_neve(x, lung + r, r, colore=neve, op=1.0, larg=1.7)
        else:
            r = rng.choice([10, 12])
            cy = lung + r + 5
            out += f'<rect x="{f(x - 3)}" y="{f(lung)}" width="6" height="6" rx="1.5" fill="#D9A93F"/>'
            out += f'<circle cx="{f(x)}" cy="{f(cy)}" r="{r}" fill="{tinte[(i // 3) % len(tinte)]}"/>'
            out += (f'<path d="M{f(x - r * 0.55)},{f(cy - r * 0.2)}A{f(r * 0.62)},{f(r * 0.62)} 0 0 1 {f(x - r * 0.1)},{f(cy - r * 0.6)}" '
                    'stroke="#FFFFFF" stroke-opacity=".75" stroke-width="1.8" stroke-linecap="round" fill="none"/>')
    return out


def festone_01():
    """In cima alla card della 01: stelle, fiocchi di neve e palline appesi (su bianco)."""
    w, h = 598, 132
    rng = random.Random(21)
    xs = [26 + i * 45.5 for i in range(13)]
    lung = [(x, 22 + 58 * (abs(x - 299) / 299) ** 1.25 + rng.uniform(-7, 7)) for x in xs]
    s = f'<rect x="0" y="0" width="598" height="4" fill="{ORO}"/>'
    s += pendenti(w, lung, rng)
    scatta("festone_01", w, h, svg(w, h, s), colori=255)


def divisore_01():
    """Divisore della 01: tre stelle d'oro tra due file di puntini (su bianco)."""
    w, h = 518, 50
    s = '<path d="M40,25H206M312,25H478" stroke="#E0A93A" stroke-width="1.6" stroke-linecap="round" stroke-dasharray="1 8"/>'
    for x, r in ((229, 8), (259, 13), (289, 8)):
        s += f'<circle cx="{x}" cy="25" r="{r * 1.1}" fill="#FFD36B" opacity=".5" filter="url(#sfoca4)"/>' + stella5(x, 26, r)
    s += stella(24, 25, 5, ROSSO, 0.9) + stella(494, 25, 5, ROSSO, 0.9)
    scatta("divisore_01", w, h, svg(w, h, s), colori=255)


def paese_01():
    """In fondo alla card della 01: il paese innevato con le finestre accese (su bianco)."""
    w, h = 598, 170
    rng = random.Random(9)
    s = """<linearGradient id="cielo-p" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".7" stop-color="#E2ECF8"/><stop offset="1" stop-color="#CFE0F4"/></linearGradient>"""
    s += f'<rect width="{w}" height="{h}" fill="url(#cielo-p)"/>'
    for _ in range(70):
        x, y, r = rng.uniform(0, w), rng.uniform(0, 110), rng.choice([1.4, 1.8, 2.3, 2.9])
        s += f'<circle cx="{f(x)}" cy="{f(y)}" r="{r}" fill="#BCD0EA" opacity="{rng.uniform(0.5, 1):.2f}"/>'
    s += '<path d="M-10,126Q150,92 300,118T610,104L610,180L-10,180Z" fill="#E3EDF9"/>'
    for x, b, hh in [(30, 120, 34), (206, 112, 30), (392, 116, 36), (572, 108, 32)]:
        s += abete(x, b, hh, hh * 0.6, piani=3, grad="g-abete-lontano", neve=True)
    # le case, da sinistra a destra, con colori e grandezze diverse
    case = [(62, 140, 58, 34, 26, "#A8323A"), (150, 134, 46, 28, 20, "#213C72"), (232, 146, 70, 40, 30, "#1E6B50"),
            (330, 136, 50, 30, 22, "#213C72"), (408, 148, 66, 38, 28, "#A8323A"), (500, 138, 52, 30, 22, "#1E6B50")]
    for x, b, cw, ch, t, muro in case:
        s += casa(x, b, cw, ch, t, muro=muro, finestre=2)
    s += '<path d="M-10,152Q140,128 300,148T610,136L610,180L-10,180Z" fill="#D6E4F5"/>'
    s += abete(22, 164, 62, 40, piani=4)
    s += abete(318, 166, 44, 30, piani=3)
    s += abete(578, 166, 70, 44, piani=4, luci=2, rng=rng, punta=True)
    s += '<path d="M-10,166Q160,146 320,164T610,154L610,180L-10,180Z" fill="#F1F6FC"/>'
    scatta("paese_01", w, h, svg(w, h, s), jpg=True)


def salotto_01(nome="testata_01"):
    """Testata della 01: il titolo e, sotto, il salotto a Natale disegnato a linea.

    Stile da biglietto d'auguri stampato: una sola linea d'oro, poche tinte piene messe un po'
    fuori registro rispetto alla linea, niente sfumature, bagliori o scritte in rilievo.
    """
    w, h = 568, 300
    LINEA, CREMA, VERDE, PARETE = "#F2C66D", "#FFF3D6", "#1E7B5C", "#0B3A7E"
    tinte, linee = [], []

    def tinta(d, colore, dx=3.0, dy=3.0):
        tinte.append(f'<path d="{d}" fill="{colore}" transform="translate({dx} {dy})"/>')

    def linea(d, larg=1.9, colore=LINEA, pieno="none"):
        linee.append(f'<path d="{d}" fill="{pieno}" stroke="{colore}" stroke-width="{larg}" stroke-linecap="round" stroke-linejoin="round"/>')

    P = 264  # pavimento
    # finestra ad arco, con la luna e la neve
    fin = f"M34,{P - 26}V186A38,38 0 0 1 110,186V{P - 26}Z"
    tinta(fin, PARETE)
    linea(fin)
    linea(f"M72,148V{P - 26}M34,198H110")
    linea(f"M26,{P - 23}H118", 2.6)
    tinte.append(f'<circle cx="93" cy="176" r="7.5" fill="{CREMA}"/>')
    for x, y in ((50, 170), (60, 186), (86, 214), (48, 222), (98, 204), (58, 208), (88, 190)):
        tinte.append(f'<circle cx="{x}" cy="{y}" r="1.6" fill="#FFFFFF"/>')

    # poltrona
    x = 166
    schienale = f"M{x - 25},{P - 34}V{P - 72}Q{x - 25},{P - 92} {x},{P - 92}Q{x + 25},{P - 92} {x + 25},{P - 72}V{P - 34}Z"
    seduta = f"M{x - 31},{P - 36}H{x + 31}V{P - 12}Q{x + 31},{P - 7} {x + 26},{P - 7}H{x - 26}Q{x - 31},{P - 7} {x - 31},{P - 12}Z"
    def bracciolo(bx):
        return f"M{bx},{P - 44}Q{bx},{P - 52} {bx + 7},{P - 52}Q{bx + 14},{P - 52} {bx + 14},{P - 44}V{P - 7}H{bx}Z"
    tinta(schienale, "#A51D24")
    cuscino = f"M{x - 12},{P - 62}L{x + 8},{P - 66}L{x + 13},{P - 44}L{x - 8},{P - 40}Z"
    linea(schienale, pieno=ROSSO)
    linea(cuscino, pieno=CREMA)
    linea(seduta, pieno=ROSSO)
    linea(bracciolo(x - 40), pieno=ROSSO)
    linea(bracciolo(x + 26), pieno=ROSSO)
    linea(f"M{x - 26},{P - 7}V{P}M{x + 26},{P - 7}V{P}", 2.4)

    # camino
    cx = 300
    corpo = f"M{cx - 74},{P}V174H{cx + 74}V{P}"
    tinta(f"M{cx - 74},{P}V174H{cx + 74}V{P}Z", "#A8483A")
    bocca = f"M{cx - 31},{P}V{P - 30}A31,31 0 0 1 {cx + 31},{P - 30}V{P}Z"
    tinte.append(f'<path d="{bocca}" fill="{NOTTE}" transform="translate(3 3)"/>')
    linea(corpo)
    linea(bocca)
    mensola = f"M{cx - 84},164H{cx + 84}V174H{cx - 84}Z"
    tinta(mensola, CREMA)
    linea(mensola)
    # qualche mattone accennato
    linea(f"M{cx - 66},{P - 16}h16M{cx - 60},{P - 34}h14M{cx + 46},{P - 20}h16M{cx + 44},{P - 40}h14M{cx - 68},{P - 52}h10M{cx + 56},{P - 56}h10", 1.4, "#E9A08F")
    # fuoco
    fiamma = (f"M{cx - 15},{P - 5}C{cx - 24},{P - 18} {cx - 12},{P - 26} {cx - 10},{P - 38}C{cx - 3},{P - 30} {cx + 1},{P - 34} {cx},{P - 46}"
              f"C{cx + 12},{P - 34} {cx + 19},{P - 20} {cx + 14},{P - 5}Z")
    tinte.append(f'<path d="{fiamma}" fill="#F59E3B" transform="translate(2 2)"/>')
    tinte.append(f'<path d="M{cx - 6},{P - 5}C{cx - 11},{P - 13} {cx - 3},{P - 18} {cx - 1},{P - 26}C{cx + 6},{P - 18} {cx + 9},{P - 12} {cx + 6},{P - 5}Z" fill="{CREMA}" transform="translate(2 2)"/>')
    linea(fiamma)
    linea(f"M{cx - 22},{P - 3}H{cx + 22}", 3.2)
    # calze appese alla mensola
    for sx, col in ((cx - 60, ROSSO), (cx - 36, CREMA), (cx + 36, VERDE), (cx + 60, ROSSO)):
        calza_d = f"M{sx - 5},180H{sx + 5}V196Q{sx + 5},199 {sx + 8},201L{sx + 12},203Q{sx + 16},206 {sx + 14},210Q{sx + 12},213 {sx + 7},212H{sx - 2}Q{sx - 6},212 {sx - 6},206Z"
        tinta(calza_d, col, 2, 2)
        linea(calza_d, 1.6)
        linea(f"M{sx - 6},184H{sx + 6}", 1.6)
        linea(f"M{sx},180V174", 1.4)
    # sulla mensola: due cornici e due candele
    for fx, fw, fh in ((cx - 58, 18, 22), (cx + 44, 16, 19)):
        cornice = f"M{fx},{164 - fh}H{fx + fw}V164H{fx}Z"
        tinta(cornice, CREMA, 2, 2)
        linea(cornice, 1.6)
        tinte.append(f'<circle cx="{fx + fw * 0.38}" cy="{164 - fh * 0.56}" r="2.6" fill="{ROSSO}"/><circle cx="{fx + fw * 0.68}" cy="{164 - fh * 0.48}" r="2.2" fill="{NOTTE}"/>')
    for kx, kh in ((cx - 8, 20), (cx + 8, 14)):
        candela = f"M{kx - 3},{164 - kh}H{kx + 3}V164H{kx - 3}Z"
        tinta(candela, CREMA, 2, 2)
        linea(candela, 1.6)
        tinte.append(f'<path d="M{kx},{164 - kh - 11}q4.5,6 0,9.5q-4.5,-3.5 0,-9.5Z" fill="#F59E3B"/>')

    # albero
    ax, cima = 458, 162
    piani = []
    for k in range(4):
        ty = cima + k * 21
        by = ty + 34
        mezzo = 18 + k * 9
        piani.append(f"M{ax},{ty}L{ax + mezzo},{by}Q{ax},{by - 7} {ax - mezzo},{by}Z")
    for d in reversed(piani):
        tinta(d, VERDE)
    for d in reversed(piani):
        linea(d)
    linea(f"M{ax - 4},{P - 5}V{P}M{ax + 4},{P - 5}V{P}", 2.2)
    for bx, by, col in ((ax - 6, 190, ROSSO), (ax + 9, 204, LINEA), (ax - 14, 218, LINEA), (ax + 4, 226, ROSSO), (ax + 22, 240, CREMA), (ax - 24, 244, ROSSO), (ax - 2, 248, LINEA)):
        tinte.append(f'<circle cx="{bx}" cy="{by}" r="3.2" fill="{col}"/>')
    stella_cima = stella5(ax, cima - 5, 9, fill=LINEA)

    # pacchetti
    for px, pw, ph, col in ((512, 30, 24, ROSSO), (540, 22, 17, CREMA)):
        box = f"M{px - pw / 2},{P - ph}H{px + pw / 2}V{P}H{px - pw / 2}Z"
        tinta(box, col, 2.5, 2.5)
        linea(box)
        linea(f"M{px},{P - ph}V{P}", 1.6)
        linea(f"M{px},{P - ph}q-9,-10 -11,-2q0,5 11,2q9,-10 11,-2q0,5 -11,2", 1.6)

    # pavimento e tappeto
    linea(f"M18,{P}H550", 2.2)
    tinte.append(f'<ellipse cx="{cx}" cy="{P + 14}" rx="104" ry="7" fill="{ROSSO}" transform="translate(2 2)"/>')
    linee.append(f'<ellipse cx="{cx}" cy="{P + 14}" rx="104" ry="7" fill="none" stroke="{LINEA}" stroke-width="1.8"/>')

    s = f'<rect width="{w}" height="{h}" fill="{NOTTE}"/>'
    for x, y, r in ((30, 40, 7), (540, 52, 6), (512, 24, 4), (22, 132, 4), (548, 128, 4)):
        s += stella(x, y, r, LINEA, 1.0)
    s += "".join(tinte) + "".join(linee) + stella_cima

    testo = f'<div style="position:absolute;left:0;top:26px;width:{w}px;text-align:center;white-space:nowrap;">'
    testo += '<div style="font-size:29px;line-height:34px;font-weight:800;letter-spacing:-0.6px;color:#FFFFFF;">Mamma, papà e i nonni erano</div>'
    testo += f'<div style="font-size:46px;line-height:60px;font-weight:900;letter-spacing:-1.8px;color:{MENTA};">i più forti del mondo.</div>'
    testo += "</div>"
    scatta(nome, w, h, svg(w, h, s) + testo, jpg=True)


# ---------------------------------------------------------------- email 02: la porta di casa, di sera
# Terzo set di illustrazioni, diverso da 00 (notte innevata) e 01 (salotto): la porta d'ingresso con
# la ghirlanda, le scale con il corrimano, il bastone nel portaombrelli. Fondo verde abete, linea crema.

VERDE_02, VERDE_CHIARO, LINEA_02, CREMA_02 = "#0F4E3A", "#2C9A68", "#F6E3B0", "#FFF3D6"


def porta_02(nome="testata_02"):
    """Testata della 02: il titolo e, sotto, la porta di casa disegnata a linea (stile biglietto stampato)."""
    w, h = 568, 300
    tinte, linee = [], []

    def tinta(d, colore, dx=3.0, dy=3.0):
        tinte.append(f'<path d="{d}" fill="{colore}" transform="translate({dx} {dy})"/>')

    def linea(d, larg=1.9, colore=LINEA_02, pieno="none"):
        linee.append(f'<path d="{d}" fill="{pieno}" stroke="{colore}" stroke-width="{larg}" stroke-linecap="round" stroke-linejoin="round"/>')

    P = 264
    cx = 284
    # lampione a sinistra
    linea(f"M62,{P}V168", 2.4)
    lamp = "M52,168H72L68,148H56Z"
    tinta(lamp, ORO, 2, 2)
    linea(lamp)
    linea("M50,146H74M62,146V140", 2.2)
    # finestra accesa
    fin = f"M124,{P - 30}V180H196V{P - 30}Z"
    tinta(fin, ORO)
    linea(fin)
    linea(f"M160,180V{P - 30}M124,206H196")
    linea(f"M116,{P - 27}H204", 2.6)
    tinte.append(f'<path d="M118,{P - 28}Q138,{P - 38} 160,{P - 31}T202,{P - 28}Z" fill="#FFFFFF"/>')
    # scalini
    s1 = f"M{cx - 52},{P}V{P - 11}H{cx + 52}V{P}Z"
    s2 = f"M{cx - 42},{P - 11}V{P - 22}H{cx + 42}V{P - 11}Z"
    for d in (s1, s2):
        tinta(d, CREMA_02, 2, 2)
        linea(d)
    # porta ad arco, con la cornice
    Y = P - 22
    porta = f"M{cx - 28},{Y}V{Y - 56}A28,28 0 0 1 {cx + 28},{Y - 56}V{Y}Z"
    tinta(porta, ROSSO)
    linea(porta)
    linea(f"M{cx - 36},{Y}V{Y - 56}A36,36 0 0 1 {cx + 36},{Y - 56}V{Y}")
    tinte.append(f'<circle cx="{cx + 19}" cy="{Y - 30}" r="2.8" fill="{ORO}"/>')
    # ghirlanda sulla porta
    linee.append(f'<circle cx="{cx}" cy="{Y - 52}" r="12" fill="none" stroke="{VERDE_CHIARO}" stroke-width="7"/>')
    linee.append(f'<circle cx="{cx}" cy="{Y - 52}" r="12" fill="none" stroke="{LINEA_02}" stroke-width="1.3" stroke-dasharray="1.5 5" stroke-linecap="round"/>')
    linee.append(f'<path d="M{cx},{Y - 41}l-7,7v-9zM{cx},{Y - 41}l7,7v-9z" fill="{ROSSO}" stroke="{LINEA_02}" stroke-width="1.2" stroke-linejoin="round"/>')
    # lanterna accanto alla porta
    lant = f"M{cx - 62},{Y - 44}H{cx - 50}V{Y - 28}H{cx - 62}Z"
    tinta(lant, ORO, 2, 2)
    linea(lant, 1.6)
    linea(f"M{cx - 64},{Y - 44}L{cx - 56},{Y - 52}L{cx - 48},{Y - 44}M{cx - 56},{Y - 52}V{Y - 58}H{cx - 46}", 1.6)
    # corrimano delle scale
    linea(f"M{cx + 62},{P}V{P - 30}L{cx + 42},{P - 50}V{P - 22}", 2.4)
    # portaombrelli con il bastone e l'ombrello
    bx = cx + 104
    vaso = f"M{bx - 11},{P - 32}H{bx + 11}L{bx + 9},{P}H{bx - 9}Z"
    linea(f"M{bx - 4},{P - 30}V{P - 78}A7,7 0 0 1 {bx + 10},{P - 78}V{P - 72}", 3.4)
    linea(f"M{bx + 5},{P - 30}L{bx + 12},{P - 64}", 2.4, ROSSO)
    linea(f"M{bx + 12},{P - 64}q2,-7 7,-3", 2.0, ROSSO)
    tinta(vaso, CREMA_02, 2, 2)
    linea(vaso, pieno=VERDE_02)
    linea(f"M{bx - 10},{P - 22}H{bx + 10}", 1.4)
    # abete in vaso, con le luci
    ax, cima = 462, 168
    piani = []
    for k in range(4):
        ty = cima + k * 19
        by = ty + 32
        mezzo = 16 + k * 8
        piani.append(f"M{ax},{ty}L{ax + mezzo},{by}Q{ax},{by - 6} {ax - mezzo},{by}Z")
    for d in reversed(piani):
        tinta(d, VERDE_CHIARO)
    for d in reversed(piani):
        linea(d)
    vasetto = f"M{ax - 10},{P - 12}H{ax + 10}L{ax + 8},{P}H{ax - 8}Z"
    tinta(vasetto, ROSSO, 2, 2)
    linea(vasetto)
    for x, y, col in ((ax - 5, 196, ROSSO), (ax + 8, 210, ORO), (ax - 12, 224, ORO), (ax + 3, 232, ROSSO), (ax + 18, 244, CREMA_02), (ax - 20, 246, ROSSO)):
        tinte.append(f'<circle cx="{x}" cy="{y}" r="3" fill="{col}"/>')
    stella_cima = stella5(ax, cima - 5, 8.5, fill=ORO)
    # abete piccolo a destra
    ax2 = 520
    for k in range(3):
        ty = 214 + k * 15
        d = f"M{ax2},{ty}L{ax2 + 11 + k * 6},{ty + 24}Q{ax2},{ty + 19} {ax2 - 11 - k * 6},{ty + 24}Z"
        tinta(d, VERDE_CHIARO, 2, 2)
        linea(d, 1.7)
    linea(f"M{ax2},{P - 6}V{P}", 2.2)
    # terra e cumuli di neve
    linea(f"M18,{P}H550", 2.2)
    for x0, x1 in ((84, 118), (392, 432), (486, 506)):
        tinte.append(f'<path d="M{x0},{P}Q{(x0 + x1) / 2},{P - 12} {x1},{P}Z" fill="#FFFFFF"/>')
    # neve che cade
    neve = [(24, 70), (92, 128), (30, 196), (104, 150), (222, 150), (236, 196), (410, 150), (424, 208), (498, 150), (552, 132),
            (536, 190), (548, 40), (26, 24), (220, 232), (350, 168), (88, 216), (508, 196)]
    s = f'<rect width="{w}" height="{h}" fill="{VERDE_02}"/>'
    for x, y in neve:
        s += f'<circle cx="{x}" cy="{y}" r="2" fill="{CREMA_02}" opacity=".85"/>'
    s += "".join(tinte) + "".join(linee) + stella_cima
    testo = f'<div style="position:absolute;left:0;top:30px;width:{w}px;text-align:center;white-space:nowrap;">'
    testo += '<div style="font-size:30px;line-height:38px;font-weight:800;letter-spacing:-0.7px;color:#FFFFFF;">Genitori e nonni, forse,</div>'
    testo += f'<div style="font-size:40px;line-height:50px;font-weight:900;letter-spacing:-1.5px;color:{MENTA};">ti nascondono una cosa.</div>'
    testo += "</div>"
    scatta(nome, w, h, svg(w, h, s) + testo, jpg=True)


def festone_02():
    """In cima alla card della 02: un filo con calze, bastoncini di zucchero, campanelle, guanti e stelle appesi
    (su bianco), a tinte piene con la linea blu notte come le lanterne in fondo all'email."""
    w, h = 598, 86
    seg = [((-10, 4), (150, 52), (299, 12)), ((299, 12), (448, 52), (608, 4))]
    verde, filo = "#1E7B5C", "#C58A1E"
    lin = f'stroke="{NOTTE}" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round"'

    def calza(x, y, col, verso=1):
        g = f'<line x1="{f(x)}" y1="{f(y)}" x2="{f(x)}" y2="{f(y + 8)}" stroke="{filo}" stroke-width="1.3"/>'
        g += f'<g transform="translate({f(x)} {f(y + 10)}) scale({0.6 * verso} 0.6)">'
        g += f'<path d="M-8,0H8V24Q8,29 13,32L20,36Q27,40 24,47Q21,53 12,52H-2Q-10,52 -9,42Z" fill="{col}" stroke="{NOTTE}" stroke-width="2.5" stroke-linejoin="round"/>'
        g += '<path d="M13,51Q21,52 23,47Q25,42 21,39Q20,47 13,51Z" fill="#FFFFFF"/>'
        g += '<path d="M-8,43Q-9,51 -2,51Q-7,48 -8,43Z" fill="#FFFFFF"/>'
        g += f'<rect x="-10" y="-5" width="20" height="11" rx="3.5" fill="#FFFFFF" stroke="{NOTTE}" stroke-width="2.5"/>'
        return g + "</g>"

    def bastoncino(x, y, verso=1):
        # il gancio guarda verso il centro; il filo lo prende in cima alla curva
        d = f"M{f(x - 6 * verso)},{f(y + 44)}V{f(y + 15)}a6.5,6.5 0 0 {1 if verso == 1 else 0} {f(13 * verso)},0V{f(y + 19)}"
        g = f'<line x1="{f(x)}" y1="{f(y)}" x2="{f(x)}" y2="{f(y + 8)}" stroke="{filo}" stroke-width="1.3"/>'
        g += f'<path d="{d}" fill="none" stroke="{NOTTE}" stroke-width="8.6" stroke-linecap="round"/>'
        g += f'<path d="{d}" fill="none" stroke="#FFFFFF" stroke-width="5.6" stroke-linecap="round"/>'
        g += f'<path d="{d}" fill="none" stroke="{ROSSO}" stroke-width="5.6" stroke-dasharray="4.2 5.2" stroke-dashoffset="2"/>'
        return g

    def campanella(x, y):
        g = f'<line x1="{f(x)}" y1="{f(y)}" x2="{f(x)}" y2="{f(y + 8)}" stroke="{filo}" stroke-width="1.3"/>'
        g += f'<circle cx="{f(x)}" cy="{f(y + 39)}" r="3.4" fill="{filo}" {lin}/>'
        g += (f'<path d="M{f(x)},{f(y + 10)}C{f(x - 9)},{f(y + 10)} {f(x - 10)},{f(y + 21)} {f(x - 11)},{f(y + 30)}L{f(x - 14)},{f(y + 36)}H{f(x + 14)}'
              f'L{f(x + 11)},{f(y + 30)}C{f(x + 10)},{f(y + 21)} {f(x + 9)},{f(y + 10)} {f(x)},{f(y + 10)}Z" fill="{ORO}" {lin}/>')
        g += f'<path d="M{f(x - 5)},{f(y + 17)}Q{f(x - 7)},{f(y + 23)} {f(x - 7.5)},{f(y + 29)}" stroke="#FFFFFF" stroke-width="1.8" stroke-linecap="round" fill="none"/>'
        g += f'<path d="M{f(x)},{f(y + 11)}l-8,-4.5v9zM{f(x)},{f(y + 11)}l8,-4.5v9z" fill="{ROSSO}" {lin}/>'
        g += f'<circle cx="{f(x)}" cy="{f(y + 11)}" r="2.6" fill="{ROSSO}" {lin}/>'
        return g

    def guanto(x, y, col, verso=1):
        g = f'<line x1="{f(x)}" y1="{f(y)}" x2="{f(x)}" y2="{f(y + 8)}" stroke="{filo}" stroke-width="1.3"/>'
        g += f'<ellipse cx="{f(x + 10 * verso)}" cy="{f(y + 25)}" rx="4.4" ry="7" transform="rotate({-28 * verso} {f(x + 10 * verso)} {f(y + 25)})" fill="{col}" {lin}/>'
        g += f'<path d="M{f(x - 8.5)},{f(y + 15)}V{f(y + 32)}Q{f(x - 8.5)},{f(y + 42)} {f(x)},{f(y + 42)}Q{f(x + 8.5)},{f(y + 42)} {f(x + 8.5)},{f(y + 32)}V{f(y + 15)}Z" fill="{col}" {lin}/>'
        g += f'<rect x="{f(x - 10)}" y="{f(y + 8)}" width="20" height="8.5" rx="3" fill="#FFFFFF" {lin}/>'
        g += stella(x, y + 29, 5, colore="#FFFFFF")
        return g

    def stellona(x, y):
        pts = []
        for i in range(10):
            rr = 13 if i % 2 == 0 else 6
            ang = -math.pi / 2 + i * math.pi / 5
            pts.append(f"{f(x + rr * math.cos(ang))},{f(y + 22 + rr * math.sin(ang))}")
        g = f'<line x1="{f(x)}" y1="{f(y)}" x2="{f(x)}" y2="{f(y + 10)}" stroke="{filo}" stroke-width="1.3"/>'
        return g + f'<polygon points="{" ".join(pts)}" fill="{ORO}" {lin}/>'

    def rametto_piatto(cx, cy, rotazioni, k=1.0):
        g = ""
        for rot in rotazioni:
            g += (f'<g transform="translate({f(cx)} {f(cy)}) rotate({rot}) scale({k})"><path d="M0,0C5,-6 8,-9 10,-5C12,-11 17,-12 18,-6C21,-11 26,-10 27,-5C29,-7 32,-4 34,0'
                  f'C32,4 29,7 27,5C26,10 21,11 18,6C17,12 12,11 10,5C8,9 5,6 0,0Z" fill="{verde}" stroke="{NOTTE}" stroke-width="{f(1.5 / k)}" stroke-linejoin="round"/>'
                  '<path d="M4,0H30" stroke="#FFFFFF" stroke-opacity=".6" stroke-width="1.1" stroke-linecap="round"/></g>')
        for ox, oy in ((-5, 3), (5, 3), (0, -4)):
            g += f'<circle cx="{f(cx + ox * k)}" cy="{f(cy + oy * k)}" r="{f(4.6 * k)}" fill="{ROSSO}" {lin}/>'
        return g

    s = ""
    for p0, p1, p2 in seg:
        s += f'<path d="M{p0[0]},{p0[1]}Q{p1[0]},{p1[1]} {p2[0]},{p2[1]}" stroke="{filo}" stroke-width="2" fill="none" stroke-linecap="round"/>'
    sinistra = ["calza_r", "bastoncino", "campanella", "guanto_v", "stella", "calza_b"]
    destra = ["calza_v", "stella", "guanto_r", "campanella", "bastoncino", "calza_r"]
    for (p0, p1, p2), nomi, verso in ((seg[0], sinistra, 1), (seg[1], destra, -1)):
        n = len(nomi)
        for k, nome in enumerate(nomi):
            t = 0.16 + k * 0.72 / (n - 1)
            x, y, _ = bez(p0, p1, p2, t if verso == 1 else t - 0.04)
            # la molletta sul filo
            s += f'<rect x="{f(x - 2.2)}" y="{f(y - 4)}" width="4.4" height="9" rx="1.4" fill="#FFFFFF" {lin}/>'
            if nome.startswith("calza"):
                s += calza(x, y + 3, {"r": ROSSO, "v": verde, "b": NOTTE}[nome[-1]], verso)
            elif nome == "bastoncino":
                s += bastoncino(x, y + 3, verso)
            elif nome == "campanella":
                s += campanella(x, y + 3)
            elif nome.startswith("guanto"):
                s += guanto(x, y + 3, {"r": ROSSO, "v": verde}[nome[-1]], verso)
            else:
                s += stellona(x, y + 3)
    s += rametto_piatto(299, 11, (158, 22), 1.05)
    s += rametto_piatto(0, 5, (8, 72), 0.8) + rametto_piatto(598, 5, (172, 108), 0.8)
    scatta("festone_02", w, h, svg(w, h, s), colori=128)


def divisore_02():
    """Divisore della 02: un rametto di agrifoglio piatto tra due file di puntini (su bianco)."""
    w, h = 518, 50
    s = '<path d="M40,25H214M304,25H478" stroke="#1E7B5C" stroke-width="1.6" stroke-linecap="round" stroke-dasharray="1 8"/>'
    for rot in (-158, -22):
        s += (f'<g transform="translate(259 27) rotate({rot})"><path d="M0,0C5,-6 8,-9 10,-5C12,-11 17,-12 18,-6C21,-11 26,-10 27,-5C29,-7 32,-4 34,0'
              f'C32,4 29,7 27,5C26,10 21,11 18,6C17,12 12,11 10,5C8,9 5,6 0,0Z" fill="#1E7B5C"/><path d="M3,0H31" stroke="#FFFFFF" stroke-opacity=".55" stroke-width="1.1" stroke-linecap="round"/></g>')
    for ox, oy in ((-5, 2), (5, 2), (0, -5)):
        s += f'<circle cx="{259 + ox}" cy="{27 + oy}" r="4.6" fill="{ROSSO}"/>'
    scatta("divisore_02", w, h, svg(w, h, s), colori=64)


def fondo_02():
    """In fondo alla card della 02: lanterne accese e abeti sulla neve, a tinte piene con la linea blu notte."""
    w, h = 598, 150
    rng = random.Random(6)
    s = f'<rect width="{w}" height="{h}" fill="#FFFFFF"/>'
    for _ in range(46):
        s += f'<circle cx="{f(rng.uniform(0, w))}" cy="{f(rng.uniform(4, 96))}" r="{rng.choice([1.6, 2.0, 2.6])}" fill="#C9DCF3"/>'
    s += '<path d="M-10,128Q150,100 300,122T610,112V160H-10Z" fill="#EAF1FA"/>'
    P = 128

    def abete_p(x, base, hh):
        o = ""
        for k in range(3):
            ty = base - hh + k * hh * 0.24
            mezzo = hh * (0.20 + k * 0.10)
            o += (f'<path d="M{f(x)},{f(ty)}L{f(x + mezzo)},{f(ty + hh * 0.42)}Q{f(x)},{f(ty + hh * 0.34)} {f(x - mezzo)},{f(ty + hh * 0.42)}Z" '
                  f'fill="#1E7B5C" stroke="{NOTTE}" stroke-width="1.6" stroke-linejoin="round"/>')
        return f'<path d="M{f(x)},{f(base - hh * 0.1)}V{f(base)}" stroke="{NOTTE}" stroke-width="2.2" stroke-linecap="round"/>' + o

    def lanterna(x, base, k=1.0, colore=ROSSO):
        lw, lh = 22 * k, 30 * k
        o = f'<path d="M{f(x - lw / 2 - 2)},{f(base)}H{f(x + lw / 2 + 2)}" stroke="{NOTTE}" stroke-width="2.4" stroke-linecap="round"/>'
        o += f'<rect x="{f(x - lw / 2)}" y="{f(base - lh)}" width="{f(lw)}" height="{f(lh)}" rx="2" fill="{CREMA_02}" stroke="{NOTTE}" stroke-width="1.6"/>'
        o += f'<path d="M{f(x - lw / 2 - 2)},{f(base - lh)}L{f(x)},{f(base - lh - 10 * k)}L{f(x + lw / 2 + 2)},{f(base - lh)}Z" fill="{colore}" stroke="{NOTTE}" stroke-width="1.6" stroke-linejoin="round"/>'
        o += f'<path d="M{f(x - 5 * k)},{f(base - lh - 9 * k)}A{f(5 * k)},{f(6 * k)} 0 0 1 {f(x + 5 * k)},{f(base - lh - 9 * k)}" fill="none" stroke="{NOTTE}" stroke-width="1.6"/>'
        o += f'<path d="M{f(x)},{f(base - lh * 0.80)}q{f(6 * k)},{f(8 * k)} 0,{f(14 * k)}q{f(-6 * k)},{f(-6 * k)} 0,{f(-14 * k)}Z" fill="#F59E3B"/>'
        o += f'<rect x="{f(x - 3 * k)}" y="{f(base - lh * 0.34)}" width="{f(6 * k)}" height="{f(lh * 0.34 - 2)}" fill="{ORO}"/>'
        return o

    for x, b, hh in ((40, P + 4, 58), (150, P - 6, 44), (236, P - 2, 66), (372, P - 2, 54), (452, P - 8, 40), (560, P - 4, 62)):
        s += abete_p(x, b, hh)
    s += lanterna(98, P + 4, 1.0) + lanterna(304, P + 6, 1.25, "#1E7B5C") + lanterna(336, P + 8, 0.8) + lanterna(506, P + 2, 1.05)
    s += '<path d="M-10,142Q160,124 320,140T610,132V160H-10Z" fill="#F4F8FC"/>'
    scatta("fondo_02", w, h, svg(w, h, s), jpg=True)


def icone_02():
    """Le quattro icone della card «Quello che smette di fare» (email 02): linea crema, sfondo trasparente."""
    w = h = 44
    st = f'stroke="{CREMA_02}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" fill="none"'
    # le scale con il corrimano
    scatta("icona_scale", w, h, svg(w, h, f'<path d="M6,37H15V29H24V21H33V13H39" {st}/><path d="M8,24L34,3M8,24V30M34,3V9" {st}/>'))
    # l'autobus
    scatta("icona_autobus", w, h, svg(w, h, f'<rect x="6" y="9" width="32" height="22" rx="5" {st}/><path d="M6,21H38M17,9V21M27,9V21" {st}/>'
                                             f'<circle cx="14" cy="34" r="3.2" fill="{CREMA_02}"/><circle cx="30" cy="34" r="3.2" fill="{CREMA_02}"/>'))
    # il buio: la luna e una stella
    scatta("icona_buio", w, h, svg(w, h, '<mask id="spi"><rect width="44" height="44" fill="#FFFFFF"/><circle cx="28" cy="17" r="12" fill="#000000"/></mask>'
                                          f'<circle cx="20" cy="23" r="14" fill="{CREMA_02}" mask="url(#spi)"/>' + stella(33, 13, 6, ORO, 1.0) + stella(36, 30, 3.4, CREMA_02, 1.0)))
    # la pioggia (le scuse per non uscire)
    scatta("icona_pioggia", w, h, svg(w, h, f'<path d="M13,25H31A7,7 0 0 0 31,11A10,10 0 0 0 12,12A6.5,6.5 0 0 0 13,25Z" {st}/><path d="M15,31L13,36M22,31L20,36M29,31L27,36" {st}/>'))
    # il bastone
    scatta("icona_bastone", w, h, svg(w, h, f'<path d="M27,39V14A7.5,7.5 0 0 0 12,14V19" stroke="{CREMA_02}" stroke-width="3.6" stroke-linecap="round" fill="none"/>'
                                             f'<path d="M24,39H30" stroke="{CREMA_02}" stroke-width="3" stroke-linecap="round"/>'))


def scene_02():
    """Le tre icone della card «Immagina di rivederla» (email 02): linea verde abete, sfondo trasparente."""
    w = h = 30
    st = 'stroke="#14664A" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" fill="none"'
    # la borsa della spesa
    scatta("icona_borsa", w, h, svg(w, h, f'<path d="M6,11H24L22,26H8Z" {st}/><path d="M11,14V9A4,4 0 0 1 19,9V14" {st}/>'))
    # i gradini di casa
    scatta("icona_gradini", w, h, svg(w, h, f'<path d="M3,26H10V20H16V14H22V8H27" {st}/>'))
    # le strisce per attraversare
    scatta("icona_strisce", w, h, svg(w, h, f'<path d="M4,7H26M4,23H26" {st}/><path d="M8,12V18M13,12V18M18,12V18M23,12V18" stroke="#14664A" stroke-width="2.8" stroke-linecap="round"/>'))


# ---------------------------------------------------------------- email 03
# La 03 è «Ti hanno insegnato a camminare»: fuori, sulla neve, gli scarponi grandi accanto a quelli piccoli
# e due file di impronte; in cima un nastro con il fiocco, perché si comincia a parlare del regalo.

ROSSO_03, LINEA_03, CREMA_03, NEVE_03 = "#A51D24", "#F6E3B0", "#FFF3D6", "#FFF8EC"


def passi_03(nome="testata_03"):
    """Testata della 03: il titolo e, sotto, gli scarponi grandi e piccoli sulla neve, con le impronte (stile biglietto stampato)."""
    w, h = 568, 300
    tinte, linee = [], []

    def tinta(d, colore, dx=3.0, dy=3.0):
        tinte.append(f'<path d="{d}" fill="{colore}" transform="translate({dx} {dy})"/>')

    def linea(d, larg=1.9, colore=LINEA_03, pieno="none"):
        linee.append(f'<path d="{d}" fill="{pieno}" stroke="{colore}" stroke-width="{larg}" stroke-linecap="round" stroke-linejoin="round"/>')

    P = 264

    def scarpone(x, k, colore):
        B = P - 6  # la suola sta sopra la neve
        corpo = (f"M{f(x)},{B}V{f(B - 34 * k)}H{f(x + 14 * k)}V{f(B - 14 * k)}Q{f(x + 14 * k)},{f(B - 10 * k)} {f(x + 19 * k)},{f(B - 9 * k)}"
                 f"L{f(x + 27 * k)},{f(B - 7 * k)}Q{f(x + 34 * k)},{f(B - 6 * k)} {f(x + 34 * k)},{B}Z")
        tinta(corpo, colore, 2.5, 2.5)
        linea(corpo)
        orlo = f"M{f(x - 2 * k)},{f(B - 33 * k)}V{f(B - 41 * k)}H{f(x + 16 * k)}V{f(B - 33 * k)}Z"
        tinta(orlo, CREMA_03, 0, 0)
        linea(orlo)
        linea(f"M{f(x + 14 * k)},{f(B - 26 * k)}H{f(x + 8 * k)}M{f(x + 14 * k)},{f(B - 19 * k)}H{f(x + 8 * k)}", 1.6)
        linea(f"M{f(x - 1.5 * k)},{B}H{f(x + 35.5 * k)}", 3.2)

    # slitta con un pacco, a sinistra
    linea(f"M54,{P - 4}H136Q150,{P - 4} 150,{P - 18}Q150,{P - 25} 143,{P - 24}", 2.6)
    linea(f"M72,{P - 4}V{P - 20}M124,{P - 4}V{P - 20}", 2.2)
    asse = f"M60,{P - 20}H134V{P - 27}H60Z"
    tinta(asse, ORO, 2, 2)
    linea(asse)
    pacco = f"M76,{P - 27}V{P - 62}H118V{P - 27}Z"
    tinta(pacco, VERDE_CHIARO)
    linea(pacco)
    cop = f"M72,{P - 62}V{P - 71}H122V{P - 62}Z"
    tinta(cop, VERDE_CHIARO)
    linea(cop)
    linea(f"M97,{P - 27}V{P - 71}", 4.2, CREMA_03)
    linea(f"M97,{P - 71}C84,{P - 90} 72,{P - 80} 97,{P - 71}C122,{P - 80} 110,{P - 90} 97,{P - 71}", 1.9, LINEA_03, CREMA_03)
    # scarponi grandi e scarponi piccoli, al centro
    scarpone(196, 1.45, VERDE_CHIARO)
    scarpone(254, 1.45, VERDE_CHIARO)
    scarpone(322, 0.85, ORO)
    scarpone(360, 0.85, ORO)
    # abete con la stella e due pacchi, a destra
    ax, cima = 458, 150
    piani = []
    for k in range(4):
        ty = cima + k * 21
        by = ty + 36
        mezzo = 18 + k * 9
        piani.append(f"M{ax},{ty}L{ax + mezzo},{by}Q{ax},{by - 6} {ax - mezzo},{by}Z")
    for d in reversed(piani):
        tinta(d, VERDE_CHIARO)
    for d in reversed(piani):
        linea(d)
    linea(f"M{ax},{P - 14}V{P}", 2.6)
    for x, y, col in ((ax - 6, 184, ORO), (ax + 9, 200, CREMA_03), (ax - 14, 216, CREMA_03), (ax + 4, 226, ORO), (ax + 22, 240, ORO), (ax - 24, 242, CREMA_03)):
        tinte.append(f'<circle cx="{x}" cy="{y}" r="3.1" fill="{col}"/>')
    stella_cima = stella5(ax, cima - 6, 9.5, fill=ORO)
    p1 = f"M506,{P}V{P - 26}H534V{P}Z"
    tinta(p1, ORO, 2, 2)
    linea(p1)
    linea(f"M520,{P}V{P - 26}", 3.6, CREMA_03)
    linea(f"M520,{P - 26}C512,{P - 38} 504,{P - 31} 520,{P - 26}C536,{P - 31} 528,{P - 38} 520,{P - 26}", 1.7, LINEA_03, CREMA_03)
    p2 = f"M538,{P}V{P - 17}H556V{P}Z"
    tinta(p2, VERDE_CHIARO, 2, 2)
    linea(p2)
    linea(f"M547,{P}V{P - 17}", 3.0, CREMA_03)
    # la neve che cade
    neve = [(26, 26), (544, 34), (22, 112), (548, 118), (36, 176), (196, 160), (176, 208), (304, 150), (388, 166), (372, 214),
            (540, 176), (158, 136), (410, 134), (30, 226), (296, 200), (556, 222)]
    s = f'<rect width="{w}" height="{h}" fill="{ROSSO_03}"/>'
    for x, y in neve:
        s += f'<circle cx="{x}" cy="{y}" r="2" fill="{CREMA_03}" opacity=".85"/>'
    s += "".join(tinte) + "".join(linee) + stella_cima
    # la neve a terra, davanti a tutto, con due file di impronte: quelle grandi e quelle piccole
    s += f'<path d="M0,{P - 3}Q120,{P - 9} 284,{P - 3}T568,{P - 5}V{h}H0Z" fill="{NEVE_03}"/>'
    for i, x in enumerate(range(22, 196, 29)):
        s += f'<ellipse cx="{x}" cy="{275 + (i % 2) * 6}" rx="7.5" ry="3.2" fill="#E3C8A2"/>'
    for i, x in enumerate(range(34, 318, 20)):
        s += f'<ellipse cx="{x}" cy="{289 + (i % 2) * 4}" rx="4.2" ry="2" fill="#E3C8A2"/>'
    testo = f'<div style="position:absolute;left:0;top:28px;width:{w}px;text-align:center;white-space:nowrap;">'
    testo += '<div style="font-size:28px;line-height:36px;font-weight:800;letter-spacing:-0.7px;color:#FFFFFF;">Mamma, papà e i nonni ti hanno</div>'
    testo += '<div style="font-size:42px;line-height:52px;font-weight:900;letter-spacing:-1.6px;color:#FFDD85;">insegnato a camminare.</div>'
    testo += "</div>"
    scatta(nome, w, h, svg(w, h, s) + testo, jpg=True)


def festone_03():
    """In cima alla card della 03: un nastro da regalo con il fiocco al centro (su bianco), a tinte piene con la linea blu notte."""
    w, h = 598, 74
    lin = f'stroke="{NOTTE}" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"'
    s = f'<rect x="-4" y="14" width="606" height="18" fill="#1E7B5C" {lin}/>'
    s += f'<path d="M0,19H598M0,27H598" stroke="{ORO}" stroke-width="1.4"/>'
    for m in (1, -1):
        s += f'<g transform="translate(299 0) scale({m} 1)">'
        s += f'<path d="M-5,27L-24,66L-13,61L-5,70L4,30Z" fill="#B3222A" {lin}/>'
        s += f'<path d="M0,23C-18,0 -56,-2 -58,20C-59,42 -20,40 0,23Z" fill="{ROSSO}" {lin}/>'
        s += f'<path d="M-8,21C-22,10 -40,9 -47,18" stroke="#FFFFFF" stroke-opacity=".7" stroke-width="2" fill="none" stroke-linecap="round"/>'
        s += "</g>"
    s += f'<rect x="290" y="13" width="18" height="20" rx="5.5" fill="{ROSSO}" {lin}/>'
    for x in (52, 128, 204, 394, 470, 546):
        s += stella5(x, 49 if x in (128, 470) else 44, 5.5, fill=ORO)
    scatta("festone_03", w, h, svg(w, h, s), colori=128)


def divisore_03():
    """Divisore della 03: un pacchetto regalo piatto tra due file di puntini (su bianco)."""
    w, h = 518, 50
    lin = f'stroke="{NOTTE}" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round"'
    s = '<path d="M40,27H222M296,27H478" stroke="#C58A1E" stroke-width="1.6" stroke-linecap="round" stroke-dasharray="1 8"/>'
    s += f'<rect x="246" y="22" width="26" height="20" rx="2" fill="{ROSSO}" {lin}/>'
    s += f'<rect x="243" y="16" width="32" height="8" rx="2" fill="{ROSSO}" {lin}/>'
    s += f'<path d="M259,16V42" stroke="{ORO}" stroke-width="4.6"/>'
    s += f'<path d="M259,16C250,4 241,10 259,16C277,10 268,4 259,16Z" fill="{ORO}" {lin}/>'
    scatta("divisore_03", w, h, svg(w, h, s), colori=64)


def fondo_03():
    """In fondo alla card della 03: la casa con la finestra accesa e due file di impronte sulla neve, grandi e piccole."""
    w, h = 598, 150
    rng = random.Random(9)
    lin = f'stroke="{NOTTE}" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"'
    s = f'<rect width="{w}" height="{h}" fill="#FFFFFF"/>'
    for _ in range(46):
        s += f'<circle cx="{f(rng.uniform(0, w))}" cy="{f(rng.uniform(4, 84))}" r="{rng.choice([1.6, 2.0, 2.6])}" fill="#C9DCF3"/>'
    s += '<path d="M-10,112Q150,92 300,106T610,98V160H-10Z" fill="#EAF1FA"/>'

    def abete_p(x, base, hh):
        o = ""
        for k in range(3):
            ty = base - hh + k * hh * 0.24
            mezzo = hh * (0.20 + k * 0.10)
            o += (f'<path d="M{f(x)},{f(ty)}L{f(x + mezzo)},{f(ty + hh * 0.42)}Q{f(x)},{f(ty + hh * 0.34)} {f(x - mezzo)},{f(ty + hh * 0.42)}Z" '
                  f'fill="#1E7B5C" {lin}/>')
        return f'<path d="M{f(x)},{f(base - hh * 0.1)}V{f(base)}" stroke="{NOTTE}" stroke-width="2.2" stroke-linecap="round"/>' + o

    for x, b, hh in ((34, 110, 50), (92, 104, 36), (372, 100, 40), (566, 102, 52)):
        s += abete_p(x, b, hh)
    # la casa, a destra
    cx, base = 470, 104
    s += f'<rect x="{cx + 18}" y="{base - 78}" width="11" height="20" fill="#B3222A" {lin}/>'
    s += f'<rect x="{cx - 38}" y="{base - 44}" width="76" height="44" fill="{CREMA_03}" {lin}/>'
    s += f'<path d="M{cx - 48},{base - 42}L{cx},{base - 78}L{cx + 48},{base - 42}Z" fill="{ROSSO}" {lin}/>'
    s += f'<path d="M{cx - 40},{base - 49}L{cx},{base - 79}L{cx + 40},{base - 49}Q{cx + 20},{base - 54} {cx},{base - 66}Q{cx - 20},{base - 54} {cx - 40},{base - 49}Z" fill="#FFFFFF" {lin}/>'
    s += f'<rect x="{cx - 9}" y="{base - 28}" width="18" height="28" rx="2" fill="#1E7B5C" {lin}/>'
    s += f'<circle cx="{cx + 4.5}" cy="{base - 13}" r="1.6" fill="{ORO}"/>'
    for x0 in (cx - 31, cx + 15):
        s += f'<rect x="{x0}" y="{base - 32}" width="16" height="16" rx="1.5" fill="{ORO}" {lin}/><path d="M{x0 + 8},{base - 32}V{base - 16}M{x0},{base - 24}H{x0 + 16}" stroke="{NOTTE}" stroke-width="1.2"/>'
    s += '<path d="M-10,132Q160,112 320,128T610,120V160H-10Z" fill="#F4F8FC"/>'
    # due file di impronte che arrivano alla porta: quelle grandi e, accanto, quelle piccole
    p0, p1, p2 = (20, 138), (250, 142), (462, 110)
    n = 13
    for i in range(n):
        t = (i + 0.5) / n
        x, y, _ = bez(p0, p1, p2, t)
        x2, y2, _ = bez(p0, p1, p2, min(1, t + 0.02))
        ang = math.degrees(math.atan2(y2 - y, x2 - x))
        k = 1.0 - 0.45 * t
        lato = 3.2 * k if i % 2 else -3.2 * k
        s += f'<ellipse cx="{f(x)}" cy="{f(y + lato)}" rx="{f(8 * k)}" ry="{f(3.4 * k)}" transform="rotate({f(ang)} {f(x)} {f(y + lato)})" fill="#A9BEDD"/>'
    q0, q1, q2 = (30, 122), (240, 126), (454, 108)
    n = 20
    for i in range(n):
        t = (i + 0.5) / n
        x, y, _ = bez(q0, q1, q2, t)
        x2, y2, _ = bez(q0, q1, q2, min(1, t + 0.02))
        ang = math.degrees(math.atan2(y2 - y, x2 - x))
        k = 1.0 - 0.45 * t
        lato = 2.0 * k if i % 2 else -2.0 * k
        s += f'<ellipse cx="{f(x)}" cy="{f(y + lato)}" rx="{f(4.4 * k)}" ry="{f(2.1 * k)}" transform="rotate({f(ang)} {f(x)} {f(y + lato)})" fill="#A9BEDD"/>'
    scatta("fondo_03", w, h, svg(w, h, s), jpg=True)


def icone_03():
    """Le tre icone della card «Com'è il trattamento» (email 03): linea crema, sfondo trasparente."""
    w = h = 44
    st = f'stroke="{CREMA_02}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" fill="none"'
    # la piuma: tecniche dolci
    scatta("icona_piuma", w, h, svg(w, h, f'<path d="M12,33C9,19 19,7 37,7C37,25 26,35 12,33Z" {st}/><path d="M7,38L27,17M17,28H25M21,23H30" {st}/>'))
    # la mano: un lavoro fatto con le mani
    scatta("icona_mano", w, h, svg(w, h, '<path d="M14,25V14a2.7,2.7 0 0 1 5.4,0V21V9.5a2.7,2.7 0 0 1 5.4,0V21V11a2.7,2.7 0 0 1 5.4,0V22V15.5a2.7,2.7 0 0 1 5.4,0V28'
                                          f'Q35.6,39 25,39H23Q17,39 13.5,34L7.2,25.6a2.8,2.8 0 0 1 4.4,-3.4Z" {st}/>'))
    # l'orologio: un'ora tutta per loro
    scatta("icona_orologio", w, h, svg(w, h, f'<circle cx="22" cy="22" r="15" {st}/><path d="M22,12V22L29,26" {st}/>'))


def scene_03():
    """Le tre icone della card «Immagina il prossimo Natale» (email 03): linea verde abete, sfondo trasparente."""
    w = h = 30
    st = 'stroke="#14664A" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" fill="none"'
    # le posate: a tavola con tutti
    scatta("icona_posate", w, h, svg(w, h, f'<path d="M6,4V9.5A3.5,3.5 0 0 0 13,9.5V4M9.5,4V26" {st}/><path d="M20,26V4C25,7 25,15 20,17" {st}/>'))
    # la sedia: alzarsi da tavola da soli
    scatta("icona_sedia", w, h, svg(w, h, f'<path d="M9,4V26M9,16H22V26M9,9H14" {st}/>'))
    # le impronte: due passi insieme
    scatta("icona_passi", w, h, svg(w, h, '<ellipse cx="10" cy="15" rx="3.7" ry="5.4" fill="#14664A"/><circle cx="10" cy="24.5" r="2.5" fill="#14664A"/>'
                                           '<ellipse cx="20.5" cy="8.5" rx="3.7" ry="5.4" fill="#14664A"/><circle cx="20.5" cy="18" r="2.5" fill="#14664A"/>'))


TUTTE = {"festone_alto": festone_alto, "quattro_00": quattro_00, "testata_00": testata_regalo, "testata_00_paese": lambda: testata(luna=520, nome="testata_00_paese"), "testata_00_prima": lambda: testata(TITOLO_00_PRIMA, nome="testata_00_prima"), "regalo": regalo, "agrifoglio": rametto,
         "divisore": divisore, "luminarie": luminarie, "bosco": bosco,
         "stellina_01": stellina_01,
         "testata_01": testata_offerta, "testata_01_prima": lambda: salotto_01(nome="testata_01_prima"), "lettera_01": lettera_01, "icone_01": icone_01, "festone_01": festone_01, "divisore_01": divisore_01,
         "paese_01": paese_01,
         "testata_02": porta_02, "festone_02": festone_02, "divisore_02": divisore_02,
         "fondo_02": fondo_02, "icone_02": icone_02, "scene_02": scene_02,
         "testata_03": passi_03, "festone_03": festone_03, "divisore_03": divisore_03,
         "fondo_03": fondo_03, "icone_03": icone_03, "scene_03": scene_03}

if __name__ == "__main__":
    filtro = sys.argv[1] if len(sys.argv) > 1 else ""
    for nome, fn in TUTTE.items():
        if (filtro == nome) if filtro in TUTTE else (filtro in nome):
            fn()
