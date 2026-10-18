# -*- coding: utf-8 -*-
"""Maestro identidad (ko = jp) con overrides opcionales, para builds de prueba de F1.

Entrada:  data/ref/master_ko.json (maestro coreano inmutable)
          --override <json>  opcional: {"<off exe>": "texto destino", ...}
Salida:   <out> (por defecto $PAWA_ROOT/번역_마스터.json), escrito con master_io.save_master
          - exe:      ko = jp
          - exe_pool: ko = jp del registro exe con el mismo off (texto completo)
          - rdb:      ko = jp
          - exe_ext:  se deja tal cual; construir con BUILD_EXE.py --no-mylife
Valida:   cada override apunta a un off existente en exe, cabe en maxb-1 bytes, conserva los
          especificadores % del jp y usa solo ASCII imprimible o ancho completo; si el off tiene gemelo en
          exe_pool, el override también se escribe ahí.

Uso:
    PAWA_ROOT=~/pawa/ws .venv/bin/python tools/en/make_identity_master.py [--override data/en/f1_test1.json]
"""
import os, sys, re, json
sys.stdout.reconfigure(encoding='utf-8')
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, 'tools'))
from master_io import load_master, save_master

SPEC = re.compile(r'%[-+ #0]*\d*(?:\.\d+)?[hlLqjzt]*[diouxXeEfgGcspn%]')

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
    for r in m['rdb']:
        r['ko'] = r['jp']

    n_ov = 0
    if ov_path:
        pool_by_off = {r['off']: r for r in m['exe_pool']}
        ov = json.load(open(ov_path, encoding='utf-8'))
        for k, text in ov.items():
            if k.startswith('_'): continue
            off = int(k)
            r = exe_by_off.get(off)
            assert r, f"override {off}: no existe en exe"
            assert all(32 <= ord(c) < 127 or 0xFF01 <= ord(c) <= 0xFF5E for c in text), \
                f"override {off}: solo ASCII imprimible o ancho completo (U+FF01–FF5E)"
            nb = len(text.encode('utf-8'))
            assert nb <= r['maxb'] - 1, f"override {off}: {nb} B > {r['maxb'] - 1} B"
            assert SPEC.findall(text) == SPEC.findall(r['jp']), f"override {off}: especificadores distintos"
            r['ko'] = text
            if off in pool_by_off: pool_by_off[off]['ko'] = text
            n_ov += 1
            print(f"  override {off} ({nb}/{r['maxb'] - 1} B): {r['jp']}  →  {text}")

    m['meta']['note'] = 'IDENTIDAD (ko=jp) generado por tools/en/make_identity_master.py'
    save_master(m, out)
    print(f"exe {len(m['exe']):,} · exe_pool {len(m['exe_pool']):,} · rdb {len(m['rdb']):,} · "
          f"overrides {n_ov}  → {out}")

if __name__ == '__main__':
    main()
