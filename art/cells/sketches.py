"""Layout sketches (1536x1024) for the cell illustrations. Each is repainted by an image model;
the regions where the web page writes reactions (data/cells.json) are the plain areas left here."""
import sys
from pathlib import Path

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else '.')
W, H = 1536, 1024


def svg(*parts):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
            f'<rect width="{W}" height="{H}" fill="#fff"/>' + ''.join(parts) + '</svg>')


CYTO = '#f4ecd8'
MEMBRANE = 'stroke="#8d939c" stroke-width="10"'


def nucleus(cx=275, cy=250, rx=165, ry=138):
    return (f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#9fb6e3" stroke="#4d6fb3" stroke-width="9"/>'
            f'<circle cx="{cx + 25}" cy="{cy - 20}" r="{min(rx, ry) // 3}" fill="#6f8fd0"/>')


def rough_er(x=100, y=445, w=380, rows=3, gap=60):
    out = '<g fill="none" stroke="#6f8fd0" stroke-width="15" stroke-linecap="round">'
    dots = '<g fill="#d5463a">'
    for i in range(rows):
        yy = y + i * gap
        out += f'<path d="M{x} {yy} C{x + 100} {yy - 25} {x + 240} {yy - 25} {x + w} {yy + 13}"/>'
        for j in range(6):
            dots += f'<circle cx="{x + 40 + j * (w - 60) // 5}" cy="{yy - 16 + (j % 2) * 2}" r="5"/>'
    return out + '</g>' + dots + '</g>'


def golgi(x=500, y=135):
    return ('<g fill="none" stroke="#7d9bd6" stroke-width="12" stroke-linecap="round">'
            + ''.join(f'<path d="M{x - (i % 2) * 5} {y + i * 32} q{65 + (i % 2) * 5} -32 {130 + (i % 2) * 10} 0"/>' for i in range(3))
            + '</g>')


def vesicles():
    return ('<circle cx="560" cy="320" r="36" fill="#f2b45c" stroke="#c98526" stroke-width="6"/>'
            '<circle cx="600" cy="405" r="21" fill="#e7837a" stroke="#b9554c" stroke-width="5"/>')


def mito(x=700, y=560, w=770, h=400, r=130):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="#e2b58e" stroke="#9a6a43" stroke-width="10"/>'
            f'<rect x="{x + 24}" y="{y + 24}" width="{w - 48}" height="{h - 48}" rx="{r - 18}" fill="#f6e2cc" stroke="#b9875c" stroke-width="6"/>')


def small_mito(x, y, w=150, h=28):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h // 2}" fill="#e2b58e" stroke="#9a6a43" stroke-width="4"/>'


ROUND_CELL = (f'<path d="M130 50 C450 30 1100 34 1400 56 C1490 68 1500 160 1498 420 C1496 700 1500 880 1420 962 '
              f'C1180 992 420 994 150 972 C55 957 40 820 42 540 C44 280 40 78 130 50Z" fill="{CYTO}" {MEMBRANE}/>')

sketches = {}

sketches['animal'] = svg(ROUND_CELL, nucleus(), rough_er(), golgi(), vesicles(), mito())

# Hepatocyte: a polyhedral cell, glycogen rosettes in the lower left, a few smooth ER tubules.
glycogen = '<g fill="#7b86a6">' + ''.join(
    f'<circle cx="{x}" cy="{y}" r="9"/><circle cx="{x + 14}" cy="{y + 6}" r="7"/><circle cx="{x + 4}" cy="{y + 16}" r="7"/>'
    for x, y in [(110, 860), (160, 900), (90, 920), (220, 930), (150, 950), (260, 890), (300, 945)]) + '</g>'
sketches['hepatocyte'] = svg(
    f'<path d="M150 40 L1380 40 L1500 200 L1500 830 L1390 985 L160 985 L36 820 L36 200 Z" fill="{CYTO}" {MEMBRANE} stroke-linejoin="round"/>',
    nucleus(), rough_er(), golgi(), vesicles(), mito(), glycogen)

# Skeletal muscle fiber: cut at both ends, a flattened nucleus under the sarcolemma, sarcoplasmic
# reticulum, striated myofibrils with small mitochondria between them in the lower left.
myo = ''
for y in (640, 735, 830):
    myo += f'<rect x="0" y="{y}" width="670" height="60" rx="18" fill="#eab0aa" stroke="#b8645c" stroke-width="4"/>'
    for x in range(20, 660, 100):
        myo += f'<rect x="{x}" y="{y}" width="40" height="60" fill="#c86e66"/><rect x="{x + 78}" y="{y}" width="5" height="60" fill="#8c3f39"/>'
myo += ''.join(small_mito(x, y) for x, y in [(40, 706), (300, 706), (150, 801), (420, 801), (60, 896), (330, 896)])
sketches['myocyte'] = svg(
    f'<rect x="-20" y="60" width="1576" height="915" fill="{CYTO}"/><path d="M0 60 H1536 M0 975 H1536" {MEMBRANE}/>',
    '<ellipse cx="300" cy="112" rx="190" ry="36" fill="#9fb6e3" stroke="#4d6fb3" stroke-width="7"/>',
    rough_er(80, 300, 400), myo, mito())

# White adipocyte: one huge lipid droplet; the nucleus is pressed flat against its rim.
sketches['adipocyte'] = svg(
    f'<path d="M180 40 C600 20 1200 28 1420 60 C1500 80 1505 200 1500 520 C1496 800 1500 900 1420 970 '
    f'C1180 1000 500 1000 200 980 C60 960 30 800 30 520 C30 240 40 60 180 40Z" fill="{CYTO}" {MEMBRANE}/>',
    '<ellipse cx="330" cy="515" rx="300" ry="440" fill="#f7e08a" stroke="#d9b84a" stroke-width="8"/>',
    '<path d="M560 140 C640 120 680 170 660 260 C640 300 610 300 600 270 C610 220 600 175 560 140Z" fill="#9fb6e3" stroke="#4d6fb3" stroke-width="7"/>',
    '<g fill="none" stroke="#6f8fd0" stroke-width="12" stroke-linecap="round"><path d="M660 600 C740 585 830 585 960 600"/><path d="M660 650 C740 635 830 635 960 650"/></g>',
    mito(990, 560, 490, 400, 120))

# Neuron: the cell body with Nissl bodies (rough ER), dendrites leaving the frame, the axon to the right.
sketches['neuron'] = svg(
    f'<path d="M70 210 C40 120 120 60 240 90 L160 0 L250 0 L320 80 C520 60 900 50 1130 90 L1200 0 L1290 0 '
    f'L1230 120 C1300 160 1290 230 1280 260 L1536 250 L1536 340 L1280 330 C1300 600 1300 820 1250 900 L1320 1024 '
    f'L1220 1024 L1160 950 C900 980 450 990 200 950 L120 1024 L30 1024 L100 900 C50 820 40 600 70 210Z" '
    f'fill="{CYTO}" {MEMBRANE} stroke-linejoin="round"/>',
    '<rect x="1330" y="245" width="90" height="100" rx="40" fill="#f3f0e6" stroke="#b9b4a4" stroke-width="5"/>'
    '<rect x="1440" y="245" width="110" height="100" rx="40" fill="#f3f0e6" stroke="#b9b4a4" stroke-width="5"/>',
    nucleus(), rough_er(), golgi(), mito(700, 560, 560, 360, 120))

# Erythrocyte: a biconcave disc seen from above, no nucleus and no organelles.
sketches['erythrocyte'] = svg(
    '<circle cx="560" cy="512" r="470" fill="#e8807a" stroke="#b9554c" stroke-width="10"/>'
    '<circle cx="560" cy="512" r="250" fill="#f1a39a"/>')

# Plant (leaf mesophyll) cell: cell wall, central vacuole, nucleus, one large chloroplast with grana,
# one large mitochondrion, a peroxisome, two more chloroplasts.
grana = ''.join(f'<rect x="{x}" y="{380 + i * 14}" width="90" height="10" rx="5" fill="#3f7a2a"/>'
                for x in (1060, 1180, 1300) for i in range(5))
sketches['plant'] = svg(
    '<rect x="14" y="14" width="1508" height="996" rx="40" fill="#e2c58f" stroke="#a9884f" stroke-width="6"/>'
    '<rect x="44" y="44" width="1448" height="936" rx="26" fill="#eef1d8" stroke="#8d939c" stroke-width="8"/>',
    '<rect x="70" y="70" width="520" height="790" rx="120" fill="#eef3f6" stroke="#9fb2bf" stroke-width="7"/>',
    nucleus(760, 150, 130, 86),
    '<rect x="980" y="64" width="500" height="430" rx="190" fill="#8cc06b" stroke="#4f8a35" stroke-width="10"/>'
    '<rect x="1000" y="84" width="460" height="390" rx="172" fill="#d8ebc4" stroke="#6fa452" stroke-width="5"/>',
    grana, mito(980, 540, 500, 410, 120),
    '<circle cx="800" cy="820" r="95" fill="#f6d79a" stroke="#c98526" stroke-width="7"/>',
    '<rect x="90" y="885" width="220" height="70" rx="35" fill="#8cc06b" stroke="#4f8a35" stroke-width="6"/>'
    '<rect x="340" y="885" width="220" height="70" rx="35" fill="#8cc06b" stroke="#4f8a35" stroke-width="6"/>')

OUT.mkdir(parents=True, exist_ok=True)
for name, text in sketches.items():
    (OUT / f'{name}.sketch.svg').write_text(text, encoding='utf-8')
print(' '.join(sketches))
