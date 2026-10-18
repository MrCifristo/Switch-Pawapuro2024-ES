# -*- coding: utf-8 -*-
"""Escribe las traducciones en el maestro del workspace (opción A: el maestro se regenera).

Entrada:  data/ref/master_ko.json (base), data/en/units.jsonl, data/en/unique.jsonl
          resultados: uno o más .jsonl {"key", "en"} (o carpetas con .jsonl); si una clave aparece
          varias veces gana la última
          --lang en (por ahora único) · --out <ruta> (por defecto $PAWA_ROOT/번역_마스터.json)
Salida:   maestro con ko = jp en todo (identidad) y, para cada clave traducida y válida, ko = enc(en)
          en todas sus instancias: exe, exe_pool, exe_ext, rdb. Los exe con gemelo en exe_pool
          reciben el mismo texto (el builder lo recorta; en pantalla se ve el pool).
          data/en/merge_report.json — conteos y claves rechazadas.
Valida:   cada traducción pasa tools/en/validate.check (tras fit_lines); las inválidas NO se
          escriben (queda el japonés) y se listan en el reporte.
          Las claves con instancias en NAME_DIC.CHK o SEN_*.CHK (nombres de jugadores) no se
          escriben: esperan su bloque propio (EN_NAMES.md).

Uso:
    PAWA_ROOT=~/pawa/ws .venv/bin/python tools/en/merge.py data/en/out/<bloque>/ [...]
"""
import os, sys, json, glob
from collections import Counter
sys.stdout.reconfigure(encoding='utf-8')
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, 'tools')); sys.path.insert(0, os.path.join(REPO, 'tools', 'en'))
from master_io import load_master, save_master
import validate as V

def results(paths):
    files = []
    for p in paths:
        files += sorted(glob.glob(os.path.join(p, '*.jsonl'))) if os.path.isdir(p) else [p]
    tr = {}
    for f in files:
        for l in open(f, encoding='utf-8'):
            if l.strip():
                r = json.loads(l); tr[r['key']] = r['en']
    return tr, files

NAME_FILES = ('NAME_DIC', 'SEN_')   # diccionario de nombres y datos de jugadores

def main():
    args = sys.argv[1:]
    lang = args[args.index('--lang') + 1] if '--lang' in args else 'en'
    assert lang == 'en', "por ahora solo --lang en"
    out = args[args.index('--out') + 1] if '--out' in args else \
        os.path.join(os.environ.get('PAWA_ROOT', '.'), '번역_마스터.json')
    skip = {args[i + 1] for i, a in enumerate(args) if a in ('--lang', '--out')}
    paths = [a for a in args if not a.startswith('--') and a not in skip]
    tr, files = results(paths)
    uniq = V.load_unique()

    # nombres de jugadores: una clave con alguna instancia en NAME_DIC o en los datos de jugadores
    # (SEN_*) queda en japonés en todas sus instancias hasta su bloque propio (EN_NAMES.md). En F4-EXE1
    # los nombres romanizados por claves compartidas con el exe corrompieron el marcador del partido
    names = set()
    for l in open(os.path.join(REPO, 'data', 'en', 'units.jsonl'), encoding='utf-8'):
        u = json.loads(l)
        if u['section'] == 'rdb' and (u['ctx'].get('file') or '').startswith(NAME_FILES): names.add(u['key'])

    good, bad = {}, {}
    n_names = 0
    for k, en in tr.items():
        if k in names: n_names += 1; continue
        u = uniq.get(k)
        if not u: bad[k] = [{'code': 'unknown', 'msg': 'clave inexistente'}]; continue
        en = V.fit_lines(u, en)
        errs = V.check(u, en)
        if errs: bad[k] = errs
        else: good[k] = V.enc(en, u['jp'])

    m = load_master(os.path.join(REPO, 'data', 'ref', 'master_ko.json'))
    exe = {r['off']: r for r in m['exe']}
    pool = {r['off']: r for r in m['exe_pool']}
    rdb = {f"{r['file']}:{r['off']}": r for r in m['rdb']}
    for r in m['exe']: r['ko'] = r['jp']
    for r in m['exe_pool']: r['ko'] = exe[r['off']]['jp']
    for r in m['rdb']: r['ko'] = r['jp']
    # exe_ext: el japonés vive en units (el maestro solo trae ko); sin traducción queda el coreano
    # actual del maestro → se reemplaza por el jp para no mezclar idiomas
    written = Counter()
    n_ext_jp = 0
    for l in open(os.path.join(REPO, 'data', 'en', 'units.jsonl'), encoding='utf-8'):
        u = json.loads(l)
        sec, uid = u['section'], u['id']
        ko = good.get(u['key'])
        if sec == 'exe_ext':
            if ko is None: ko = u['jp']; n_ext_jp += 1
            m['exe_ext'][int(uid[4:])]['ko'] = ko
            if ko != u['jp']: written[sec] += 1
            continue
        if ko is None: continue
        if sec == 'exe': exe[int(uid[4:])]['ko'] = ko
        elif sec == 'exe_pool': pool[int(uid[5:])]['ko'] = ko
        elif sec == 'rdb': rdb[uid[4:]]['ko'] = ko
        written[sec] += 1

    m['meta']['note'] = f'EN generado por tools/en/merge.py desde {len(files)} archivo(s) de resultados'
    save_master(m, out)
    rep = {'files': files, 'translations': len(tr), 'valid': len(good), 'rejected': len(bad),
           'deferred_names': n_names,
           'written_instances': dict(written), 'exe_ext_left_japanese': n_ext_jp,
           'rejected_codes': dict(Counter(e['code'] for v in bad.values() for e in v)),
           'rejected_keys': {k: v for k, v in list(bad.items())[:500]}}
    json.dump(rep, open(os.path.join(REPO, 'data', 'en', 'merge_report.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(f"traducciones {len(tr):,} · válidas {len(good):,} · rechazadas {len(bad):,} {rep['rejected_codes']}"
          f" · nombres diferidos {n_names:,}")
    print(f"instancias escritas {dict(written)} · exe_ext sin traducir (japonés) {n_ext_jp:,}  → {out}")

if __name__ == '__main__':
    main()
