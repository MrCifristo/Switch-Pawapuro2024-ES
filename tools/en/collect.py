# -*- coding: utf-8 -*-
"""Recolecta un bloque traducido (F4): desempaqueta, valida y prepara el reintento de lo que falla.

Entrada:  data/en/out/<bloque>/*.jsonl — salidas compactas {"i", "en"} de los traductores, con
          nombre <lote>.<modelo>.jsonl o <prefijo>_<lote>.<modelo>.jsonl; su .map.json está en
          data/en/batches/<bloque>_<modelo>_c/ (o _retry_<n>_<modelo>_c para reintentos)
          --round N   número de ronda de reintento a generar (por defecto 1)
          --size N    textos por lote de reintento (100; 25 para la API en xhigh, que razona más)
Salida:   data/en/out/<bloque>/<bloque>.keyed.jsonl  {"key", "en", "model"} — la mejor versión
          válida de cada clave (los reintentos sustituyen a la original solo si validan)
          data/en/batches/<bloque>_retry_<N>_<modelo>_c/batch_NNN.jsonl (+ .map.json) con los textos
          que fallan: formato compacto + "d" (traducción anterior) + "e" (errores con el límite)
          resumen: textos, válidos, fallidos por código y por modelo
Valida:   cada salida tiene su mapa; cada índice existe; validate.check tras fit_lines.

Uso:
    PAWA_ROOT=~/pawa/ws .venv/bin/python tools/en/collect.py ui1 [--round 1]
"""
import os, sys, re, json, glob
from collections import Counter, defaultdict
sys.stdout.reconfigure(encoding='utf-8')
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, 'tools', 'en'))
import validate as V
from compact import compact_item

def main():
    args = sys.argv[1:]
    block = args[0]
    rnd = int(args[args.index('--round') + 1]) if '--round' in args else 1
    size = int(args[args.index('--size') + 1]) if '--size' in args else 100
    out_dir = os.path.join(REPO, 'data', 'en', 'out', block)
    bdir = os.path.join(REPO, 'data', 'en', 'batches')
    uniq = V.load_unique()

    # salidas por orden: originales primero, luego reintentos por ronda (las posteriores ganan si validan)
    outs = []
    for p in glob.glob(os.path.join(out_dir, '*.jsonl')):
        name = os.path.basename(p)
        m = re.match(r'(?:(retry(\d+))_)?(?:(\w+?)_)?(batch_\d+)\.(\w+)\.jsonl$', name)
        if not m or name.endswith('.keyed.jsonl'): continue
        rr = int(m.group(2)) if m.group(1) else 0
        outs.append((rr, name, m.group(4), m.group(5), p))
    outs.sort()
    best, model_of, failed = {}, {}, {}
    skipped = 0
    for rr, name, batch, model, p in outs:
        sub = f'{block}_{model}_c' if rr == 0 else f'{block}_retry_{rr}_{model}_c'
        mp_path = os.path.join(bdir, sub, batch + '.map.json')
        if not os.path.exists(mp_path) and rr == 0:   # p. ej. haiku_batch_001.haiku → ui1_haiku_c
            mp_path = os.path.join(bdir, f'{block}_{model}_c', batch + '.map.json')
        assert os.path.exists(mp_path), f"{name}: falta el mapa {mp_path}"
        mp = {int(k): v for k, v in json.load(open(mp_path)).items()}
        for l in open(p, encoding='utf-8'):
            if not l.strip(): continue
            r = json.loads(l)
            assert r['i'] in mp, f"{name}: índice {r['i']} fuera del mapa"
            key = mp[r['i']]; u = uniq.get(key)
            if u is None: skipped += 1; continue          # excluido después (basura binaria)
            en = V.fit_lines(u, r['en'])
            errs = V.check(u, en)
            if not errs:
                best[key] = en; model_of[key] = model; failed.pop(key, None)
            elif key not in best:
                failed[key] = (en, errs, model)

    with open(os.path.join(out_dir, f'{block}.keyed.jsonl'), 'w', encoding='utf-8', newline='\n') as fp:
        for k, en in best.items():
            fp.write(json.dumps({'key': k, 'en': en, 'model': model_of[k]}, ensure_ascii=False) + '\n')

    # lotes de reintento, por modelo
    items_by_key = {}
    for p in glob.glob(os.path.join(bdir, f'{block}_*', 'batch_*.jsonl')):
        if os.path.basename(os.path.dirname(p)).endswith('_c'): continue   # solo lotes completos
        for l in open(p, encoding='utf-8'):
            it = json.loads(l); items_by_key[it['key']] = it
    per_model = defaultdict(list)
    for k, (en, errs, model) in failed.items():
        if len(uniq[k]['jp'].split()) and len(''.join(uniq[k]['jp'].split())) <= 2 and \
                all(x['code'] == 'empty' for x in errs):
            continue                       # fragmento de 1-2 caracteres sin contenido: queda el original
        per_model[model].append((k, en, errs))
    for model, lst in per_model.items():
        d = os.path.join(bdir, f'{block}_retry_{rnd}_{model}_c'); os.makedirs(d, exist_ok=True)
        for f in glob.glob(os.path.join(d, 'batch_*')): os.remove(f)   # la ronda se regenera entera
        for b in range(0, len(lst), size):
            chunk = lst[b:b + size]; mp = {}
            path = os.path.join(d, f'batch_{b // size + 1:03d}.jsonl')
            with open(path, 'w', encoding='utf-8', newline='\n') as fp:
                for n, (k, en, errs) in enumerate(chunk, 1):
                    o = compact_item(n, items_by_key[k], draft=en)
                    o['e'] = '; '.join(e['msg'] for e in errs)
                    mp[n] = k
                    fp.write(json.dumps(o, ensure_ascii=False, separators=(',', ':')) + '\n')
            json.dump(mp, open(path.replace('.jsonl', '.map.json'), 'w'))
    codes = Counter(e['code'] for _, errs, _ in failed.values() for e in errs)
    print(f"{block}: válidos {len(best):,} · fallidos {len(failed):,} {dict(codes)} · descartados (ya no traducibles) {skipped}")
    print(f"  por modelo (válidos): {dict(Counter(model_of.values()))} · fallidos: { {m: len(v) for m, v in per_model.items()} }")
    if failed: print(f"  reintento ronda {rnd}: data/en/batches/{block}_retry_{rnd}_<modelo>_c/")

if __name__ == '__main__':
    main()
