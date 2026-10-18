# -*- coding: utf-8 -*-
"""Pack de fuente propio (formato PWRES2 de BUILD_RDB_FROM_MASTER) para builds en inglés.

Entrada:  RES00.RDI/RDB + RES10.RDB ORIGINALES en $PAWA_ROOT (lee COMMON_2D y COMMON_2D_2ND)
          --mode latin   (único modo por ahora)
Salida:   $PAWA_ROOT/rdb_residual.pack  (reemplaza el pack coreano del workspace; el builder lo
          toma de ahí si se ejecuta SIN --no-residual). Contiene bitmaps derivados del juego:
          vive solo en el workspace, NO se commitea; este script lo regenera.
Valida:   - mismo número de glifos, mismo tamaño de cuerpo (solo se tocan bytes existentes);
          - modo latin: los glifos de ancho completo U+FF01–FF5E pasan a ancho proporcional W
            (tinta + márgenes, par). El juego usa la métrica (met >> 8) como avance Y como ancho de
            fila del bitmap (docs/EN_FONT.md): el bitmap se reempaqueta en filas de W px contiguas.
          - sustitutos (SUBST_GLYPHS): el ASCII `'` y `"` no tienen glifo; se dibujan ’ y ” sobre
            ｛ y ＾ (el texto se escribe con `{` y `^`, ver tools/en/make_identity_master.py).

Uso:
    PAWA_ROOT=~/pawa/ws .venv/bin/python tools/en/build_font_pack.py --mode latin
"""
import os, sys, struct, zlib
sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, HERE)
from rdblib import RDB
from font_inventory import parse, pixels, ink_cols, DELTA

FONTS = ('COMMON_2D.CHK', 'COMMON_2D_2ND.CHK')
LEFT_PAD, RIGHT_PAD = 2, 2
# destino ← glifo cuya forma se copia. Debe coincidir con SUBST de make_identity_master.py
SUBST_GLYPHS = {0xFF5B: 0x2019,    # ｛ ← ’  (apóstrofe / comilla simple; texto `{`)
                0xFF3E: 0x201D}    # ＾ ← ”  (comilla doble; texto `^`)

def repack(raw, w, h, x0, W):
    """Bitmap 4bpp de filas de w px → filas contiguas de W px tomadas desde la columna x0 (par)."""
    rb, nb = w // 2, W // 2
    out = bytearray(len(raw))
    for y in range(h):
        out[y * nb:(y + 1) * nb] = raw[y * rb + x0 // 2:y * rb + x0 // 2 + nb]
    return bytes(out)

def latin(body):
    body = bytearray(body)
    orig = bytes(body)
    tabs = parse(orig)
    assert len(tabs) == 2
    n = 0
    for idx, t in enumerate(tabs):
        rec0 = t['base'] + 0x3C
        index = {cp: k for k, cp in enumerate(t['recs'])}
        targets = [(cp, cp) for cp in t['recs'] if 0xFF01 <= cp <= 0xFF5E and cp not in SUBST_GLYPHS]
        targets += [(dst, src) for dst, src in SUBST_GLYPHS.items()]
        for dst, src in targets:
            assert dst in t['recs'] and src in t['recs'], f"glifo {dst:x}/{src:x} ausente"
            ic = ink_cols(pixels(orig, t, idx, src))
            if ic is None: continue
            x0 = max(0, (ic[0] - LEFT_PAD) // 2 * 2)
            W = min(t['w'] - x0, (ic[1] - x0 + 1 + RIGHT_PAD + 1) // 2 * 2)
            ps = t['base'] + t['recs'][src][0] + DELTA[idx]
            pd = t['base'] + t['recs'][dst][0] + DELTA[idx]
            body[pd:pd + t['slot']] = repack(orig[ps:ps + t['slot']], t['w'], t['h'], x0, W)
            ro = rec0 + 12 * index[dst]
            u, o2, m2 = struct.unpack_from('<III', body, ro)
            assert u == dst
            struct.pack_into('<I', body, ro + 8, (W << 8) | (m2 & 0xFF))
            n += 1
    return bytes(body), n

def runs(orig, new):
    out = []; i = 0; L = len(orig)
    while i < L:
        if orig[i] != new[i]:
            j = i
            while j < L and (orig[j] != new[j] or (j + 1 < L and orig[j + 1] != new[j + 1])): j += 1
            out.append((i, new[i:j])); i = j
        else: i += 1
    return out

def main():
    mode = sys.argv[sys.argv.index('--mode') + 1] if '--mode' in sys.argv else None
    assert mode == 'latin', "uso: --mode latin"
    root = os.environ.get('PAWA_ROOT', os.getcwd())
    R = RDB(root)
    entries = []
    for f in FONTS:
        orig = R.read_body(f)
        new, n = latin(orig)
        assert len(new) == len(orig)
        rs = runs(orig, new)
        print(f"{f}: {n} glifos modificados, {len(rs)} runs, {sum(len(b) for _, b in rs):,} B")
        entries.append((f, len(orig), rs))
    R.close()
    blob = bytearray(b'PWRES2') + struct.pack('<I', len(entries))
    for name, flen, rs in entries:
        nm = name.encode('utf-8')
        blob += struct.pack('<H', len(nm)) + nm + struct.pack('<BI', 0, flen) + struct.pack('<I', len(rs))
        for off, b in rs: blob += struct.pack('<II', off, len(b)) + b
    out = os.path.join(root, 'rdb_residual.pack')
    open(out, 'wb').write(zlib.compress(bytes(blob), 9))
    print(f"→ {out}")

if __name__ == '__main__':
    main()
