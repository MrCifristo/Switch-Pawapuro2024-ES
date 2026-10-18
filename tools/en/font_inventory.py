# -*- coding: utf-8 -*-
"""Inventario de glifos de las fuentes del juego (COMMON_2D / COMMON_2D_2ND).

Entrada:  carpeta con RES00.RDI + RES00.RDB + RES10.RDB ORIGINALES (por defecto $PAWA_ROOT).
Salida:   data/en/font_inventory.json  (codepoints, métricas y tinta por fuente/tabla; sin bitmaps)
          <out_png> opcional: lámina con los glifos ASCII/latinos (derivada del juego: NO commitear)
Valida:   para cada UNCDFONT (FNTL 56px / FNTS 44px) de cada fuente:
          - qué ASCII 32–126, latinos con acento (ES) y puntuación tipográfica existen;
          - que el glifo tenga tinta (un registro con bitmap vacío cuenta como ausente);
          - la métrica (avance) del ASCII frente a la de los kanji → ¿medio ancho real?

Uso:
    PAWA_ROOT=~/pawa/ws .venv/bin/python tools/en/font_inventory.py [--png ~/pawa/ws/logs/glyphs.png]
"""
import os, sys, json, struct
from collections import Counter
sys.stdout.reconfigure(encoding='utf-8')
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, 'tools'))
from rdblib import RDB

FONTS = ('COMMON_2D.CHK', 'COMMON_2D_2ND.CHK')
TABLES = ('FNTL', 'FNTS')
# El bitmap de cada glifo está en (tag 'UNCDFONT') + off = base + 0x10 + off, en las dos tablas.
# ARCHITECTURE §5.2 dice −6 (FNTL) / 0 (FNTS): eso lee con desfase y los glifos salen corridos con la
# cola del glifo anterior en el borde (verificado renderizando Ａ–ｚ y kanji en F1).
DELTA = {0: 16, 1: 16}

ASCII = [chr(c) for c in range(32, 127)]
SPANISH = list('áéíóúÁÉÍÓÚñÑüÜ¿¡')
LATIN1 = [chr(c) for c in range(0xA0, 0x100)]
TYPO = list('‘’“”–—…•·′″')
FULLWIDTH = [chr(c) for c in range(0xFF01, 0xFF5F)]

def parse(data):
    out = []; i = 0
    while True:
        i = data.find(b'UNCDFONT', i)
        if i < 0: break
        base = i - 0x10
        cnt, w, h = struct.unpack_from('<III', data, base + 0x20)
        recs = {}
        for k in range(cnt):
            u, off, met = struct.unpack_from('<III', data, base + 0x3C + 12 * k)
            recs[u] = (off, met)
        out.append(dict(base=base, cnt=cnt, w=w, h=h, recs=recs, slot=w * h // 2))
        i += 8
    return out

def pixels(data, t, idx, cp):
    """Bitmap 4bpp → lista de filas de intensidades 0..15 (nibble bajo primero).
    Como el juego: el ancho de fila es la métrica (met >> 8) si es válida, si no el de la celda."""
    off, met = t['recs'][cp]
    p = t['base'] + off + DELTA[idx]
    raw = data[p:p + t['slot']]
    w = met >> 8 if 0 < met >> 8 <= t['w'] else t['w']; rows = []
    for y in range(t['h']):
        row = []
        for b in raw[y * w // 2:(y + 1) * w // 2]:
            row += [b & 0xF, b >> 4]
        rows.append(row)
    return rows

def ink_cols(rows):
    cols = [x for x in range(len(rows[0])) if any(r[x] for r in rows)]
    return (cols[0], cols[-1]) if cols else None

def main():
    src = os.environ.get('PAWA_ROOT', os.getcwd())
    png = sys.argv[sys.argv.index('--png') + 1] if '--png' in sys.argv else None
    R = RDB(src)
    bodies = {f: R.read_body(f) for f in FONTS}
    R.close()

    inv = {'source': 'RDB original v1.15.0', 'fonts': {}}
    sheet = []                                 # (font, tabla, char, rows)
    for f in FONTS:
        data = bodies[f]
        tabs = parse(data)
        assert len(tabs) == 2, f"{f}: se esperaban 2 UNCDFONT, hay {len(tabs)}"
        inv['fonts'][f] = {}
        for idx, t in enumerate(tabs):
            name = TABLES[idx]
            mets = Counter(m for _, m in t['recs'].values())
            def info(ch):
                cp = ord(ch)
                if cp not in t['recs']: return None
                rows = pixels(data, t, idx, cp)
                ic = ink_cols(rows)
                return {'met': t['recs'][cp][1] >> 8, 'ink': None if ic is None else [ic[0], ic[1]]}
            groups = {}
            for gname, chars in (('ascii', ASCII), ('spanish', SPANISH), ('latin1', LATIN1),
                                 ('typo', TYPO), ('fullwidth', FULLWIDTH)):
                groups[gname] = {ch: info(ch) for ch in chars}
            kanji_met = Counter(t['recs'][cp][1] >> 8 for cp in t['recs'] if 0x4E00 <= cp <= 0x9FFF)
            inv['fonts'][f][name] = {
                'glyphs': t['cnt'], 'cell': [t['w'], t['h']],
                'metric_hist': {str(k >> 8): v for k, v in mets.most_common(8)},
                'kanji_metric': {str(k): v for k, v in kanji_met.most_common(3)},
                'groups': groups,
            }
            if png and f == FONTS[0]:
                for ch in ASCII + SPANISH + TYPO:
                    if ord(ch) in t['recs']:
                        sheet.append((name, ch, pixels(data, t, idx, ord(ch))))

    out = os.path.join(REPO, 'data', 'en', 'font_inventory.json')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w', encoding='utf-8', newline='\n') as fp:
        json.dump(inv, fp, ensure_ascii=False, indent=1)

    # ---- reporte ----
    for f, tabs in inv['fonts'].items():
        for name, d in tabs.items():
            g = d['groups']
            def have(group):
                return [c for c, v in g[group].items() if v and v['ink'] is not None]
            def empty(group):
                return [c for c, v in g[group].items() if v and v['ink'] is None]
            def missing(group):
                return [c for c, v in g[group].items() if v is None]
            print(f"\n== {f} / {name}  celda {d['cell'][0]}x{d['cell'][1]}  glifos {d['glyphs']}")
            print(f"   métrica kanji: {d['kanji_metric']}   histograma: {d['metric_hist']}")
            for grp in ('ascii', 'spanish', 'typo', 'fullwidth'):
                h, e, m = have(grp), empty(grp), missing(grp)
                print(f"   {grp:9s} con tinta {len(h):3d} · vacíos {len(e):3d} · ausentes {len(m):3d}")
                if grp != 'fullwidth':
                    if m: print(f"      ausentes: {''.join(c if c != ' ' else '␠' for c in m)}")
                    if e: print(f"      vacíos  : {''.join(c if c != ' ' else '␠' for c in e)}")
            am = Counter(v['met'] for v in g['ascii'].values() if v)
            print(f"   métrica ASCII: {dict(am.most_common(6))}")
            fm = Counter(v['met'] for v in g['fullwidth'].values() if v)
            print(f"   métrica ancho completo (FF01–FF5E): {dict(fm.most_common(4))}")
    print(f"\n→ {out}")

    if png and sheet:
        from PIL import Image
        cols = 24; cell = 60
        for name in TABLES:
            items = [s for s in sheet if s[0] == name]
            rows_n = (len(items) + cols - 1) // cols
            img = Image.new('L', (cols * cell, rows_n * cell), 255)
            for k, (_, ch, rows) in enumerate(items):
                ox, oy = (k % cols) * cell, (k // cols) * cell
                for y, r in enumerate(rows):
                    for x, v in enumerate(r):
                        if v and x < cell and y < cell:
                            img.putpixel((ox + x, oy + y), 255 - v * 17)
                for x in range(cell): img.putpixel((ox + x, oy + cell - 1), 200)
                for y in range(cell): img.putpixel((ox + cell - 1, oy + y), 200)
            p = png.replace('.png', f'_{name}.png')
            img.save(p); print(f"→ {p}")

if __name__ == '__main__':
    main()
