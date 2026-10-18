# -*- coding: utf-8 -*-
"""Maestro identidad (ko = jp) con overrides opcionales, para builds de prueba de F1.

Entrada:  data/ref/master_ko.json (maestro coreano inmutable)
          --override <json>  opcional. Clave = off de exe ("69767353") o registro rdb
                             ("rdb:VERSUS.CHK:24520"); valor = texto destino o
                             {"jp": "<japonés esperado>", "en": "<texto destino>"}.
Salida:   <out> (por defecto $PAWA_ROOT/번역_마스터.json), escrito con master_io.save_master
          - exe:      ko = jp
          - exe_pool: ko = jp del registro exe con el mismo off (texto completo)
          - rdb:      ko = jp
          - exe_ext:  se deja tal cual; construir con BUILD_EXE.py --no-mylife
          Los overrides se escriben con SUBST aplicado (`'`→`{`, `"`→`^`): la fuente propia dibuja
          ’ y ” en esos glifos (tools/en/build_font_pack.py).
Valida:   cada override apunta a un registro existente (exe o rdb); si trae "jp", coincide con el maestro;
          cabe en maxb-1 bytes; conserva los especificadores % del jp; usa solo ASCII imprimible o
          ancho completo y no usa los caracteres reservados `{` `^`; si el off tiene gemelo en
          exe_pool, el override también se escribe ahí. Informa el ancho en píxeles (FNTS).

Uso:
    PAWA_ROOT=~/pawa/ws .venv/bin/python tools/en/make_identity_master.py [--override data/en/f1_pilot.json]
"""
import os, sys, re, json
sys.stdout.reconfigure(encoding='utf-8')
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, 'tools'))
from master_io import load_master, save_master

SPEC = re.compile(r'%[-+ #0]*\d*(?:\.\d+)?[hlLqjzt]*[diouxXeEfgGcspn%]')
SUBST = {"'": '{', '"': '^'}          # debe coincidir con SUBST_GLYPHS de build_font_pack.py
RESERVED = set(SUBST.values())

def px_width(text, metrics):
    """Ancho en px con las métricas FNTS del pack propio; None si no hay métricas cargadas."""
    if not metrics: return None
    w = 0
    for c in text:
        cp = ord(c) + 0xFEE0 if 33 <= ord(c) < 127 else ord(c)
        w += metrics.get(cp, 44 if c != ' ' else 12)
    return w

def load_metrics():
    """Métricas FNTS de COMMON_2D tras el pack, si el workspace las tiene."""
    try:
        sys.path.insert(0, os.path.join(REPO, 'tools', 'en'))
        import zlib, struct
        from rdblib import RDB
        from font_inventory import parse
        root = os.environ.get('PAWA_ROOT', '.')
        R = RDB(root); body = bytearray(R.read_body('COMMON_2D.CHK')); R.close()
        raw = zlib.decompress(open(os.path.join(root, 'rdb_residual.pack'), 'rb').read())
        o = 6; (cnt,) = struct.unpack_from('<I', raw, o); o += 4
        for _ in range(cnt):
            (nl,) = struct.unpack_from('<H', raw, o); o += 2
            nm = raw[o:o + nl].decode(); o += nl
            mode, flen = struct.unpack_from('<BI', raw, o); o += 5
            (rn,) = struct.unpack_from('<I', raw, o); o += 4
            for _ in range(rn):
                off, ln = struct.unpack_from('<II', raw, o); o += 8
                if nm == 'COMMON_2D.CHK': body[off:off + ln] = raw[o:o + ln]
                o += ln
        t = parse(bytes(body))[1]
        return {cp: met >> 8 for cp, (_, met) in t['recs'].items()}
    except Exception as e:
        print(f"  (sin métricas de fuente: {e})")
        return None

def main():
    args = sys.argv[1:]
    ov_path = args[args.index('--override') + 1] if '--override' in args else None
    out = args[args.index('--out') + 1] if '--out' in args else \
        os.path.join(os.environ.get('PAWA_ROOT', '.'), '번역_마스터.json')

    m = load_master(os.path.join(REPO, 'data', 'ref', 'master_ko.json'))
    exe_by_off = {}
    for r in m['exe']:
        r['ko'] = r['jp']; exe_by_off[r['off']] = r
    for r in m['exe_pool']:
        r['ko'] = exe_by_off[r['off']]['jp']
    rdb_by_key = {}
    for r in m['rdb']:
        r['ko'] = r['jp']; rdb_by_key[f"rdb:{r['file']}:{r['off']}"] = r

    n_ov = 0
    if ov_path:
        metrics = load_metrics()
        pool_by_off = {r['off']: r for r in m['exe_pool']}
        ov = json.load(open(ov_path, encoding='utf-8'))
        for k, v in ov.items():
            if k.startswith('_'): continue
            if k.startswith('rdb:'):
                off = k; r = rdb_by_key.get(k)
            else:
                off = int(k); r = exe_by_off.get(off)
            assert r, f"override {off}: no existe en el maestro"
            text = v['en'] if isinstance(v, dict) else v
            if isinstance(v, dict) and 'jp' in v:
                assert v['jp'] == r['jp'], f"override {off}: jp esperado {v['jp']!r} ≠ maestro {r['jp']!r}"
            assert all(32 <= ord(c) < 127 or 0xFF01 <= ord(c) <= 0xFF5E or c == '\n' for c in text), \
                f"override {off}: solo ASCII imprimible o ancho completo (U+FF01–FF5E)"
            assert not (set(text) & RESERVED), f"override {off}: usa caracteres reservados {RESERVED}"
            assert SPEC.findall(text) == SPEC.findall(r['jp']), f"override {off}: especificadores distintos"
            enc = ''.join(SUBST.get(c, c) for c in text)
            nb = len(enc.encode('utf-8'))
            assert nb <= r['maxb'] - 1, f"override {off}: {nb} B > {r['maxb'] - 1} B  ({text!r})"
            r['ko'] = enc
            if off in pool_by_off: pool_by_off[off]['ko'] = enc
            n_ov += 1
            pw = px_width(text, metrics)
            print(f"  {off} {nb:3d}/{r['maxb'] - 1:3d} B {'' if pw is None else f'{pw:5d} px'}  "
                  f"{r['jp'][:24]}  →  {text}")

    m['meta']['note'] = 'IDENTIDAD (ko=jp) generado por tools/en/make_identity_master.py'
    save_master(m, out)
    print(f"exe {len(m['exe']):,} · exe_pool {len(m['exe_pool']):,} · rdb {len(m['rdb']):,} · "
          f"overrides {n_ov}  → {out}")

if __name__ == '__main__':
    main()
