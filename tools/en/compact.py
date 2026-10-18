# -*- coding: utf-8 -*-
"""Formato compacto de lotes (F4): menos tokens de entrada y salida para el traductor/revisor.

Entrada:  pack:   data/en/batches/<lote>/batch_NNN.jsonl (formato de make_batches.py)
                  [--drafts <dir> --model <m>]  añade el borrador "d" de cada texto (para revisar)
                  [--only <archivo con claves>] solo esas claves (revisión selectiva)
          unpack: salida compacta {"i", "en"} + el .map.json del lote → {"key", "en"}
                  [--base <jsonl>]  completa con esas traducciones lo que la salida no trae
                  (revisión: el revisor solo devuelve lo que cambia)
Salida:   pack:   <out_dir>/batch_NNN.jsonl con {"i", "jp", "max"?, "ln"?, "k", "c"?, "r"?, "g"?, "d"?}
                  y <out_dir>/batch_NNN.map.json (i → key)
          unpack: <out>.jsonl con {"key", "en"}
Valida:   índices únicos por lote; unpack exige que cada i exista en el mapa.
Campos:   i índice · jp japonés · max bytes máx. · ln líneas si > 1 · k tipo · c contexto
          ("prev ‖ next", recortado a 30 car., o archivo si es NAME_DIC) · r furigana · g glosario
          [jp, en] (en_short si hay límite) · d borrador

Uso:
    .venv/bin/python tools/en/compact.py pack data/en/batches/eval data/en/batches/eval_c
    .venv/bin/python tools/en/compact.py unpack <out_compacta.jsonl> <lote.map.json> <salida.jsonl> [--base b.jsonl]
"""
import os, sys, json, glob
sys.stdout.reconfigure(encoding='utf-8')
CUT = 30

def compact_item(i, it, draft=None):
    o = {'i': i, 'jp': it['jp']}
    if it.get('maxb'): o['max'] = it['maxb'] - 1
    if it.get('lines', 1) > 1: o['ln'] = it['lines']
    o['k'] = it['kind']
    ctx = it.get('ctx') or {}
    if 'NAME' in (ctx.get('file') or ''): o['c'] = ctx['file']
    else:
        prev, nxt = (ctx.get('prev') or '')[:CUT], (ctx.get('next') or '')[:CUT]
        if prev or nxt: o['c'] = f"{prev} ‖ {nxt}"
    if it.get('ruby'): o['r'] = [f"{b}={r}" for b, r in it['ruby']]
    if it.get('gloss'): o['g'] = [[j, sh if it.get('maxb') else en] for j, en, sh in it['gloss']]
    if draft is not None: o['d'] = draft
    return o

def pack(src, dst, drafts=None, model=None, only=None):
    os.makedirs(dst, exist_ok=True)
    keep = set(open(only).read().split()) if only else None
    for p in sorted(glob.glob(os.path.join(src, 'batch_*.jsonl'))):
        name = os.path.basename(p)
        items = [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
        dr = {}
        if drafts:
            for l in open(os.path.join(drafts, name.replace('.jsonl', f'.{model}.jsonl')), encoding='utf-8'):
                r = json.loads(l); dr[r['key']] = r['en']
        out, mp = [], {}
        for n, it in enumerate(items, 1):
            if keep is not None and it['key'] not in keep: continue
            mp[n] = it['key']
            out.append(compact_item(n, it, dr.get(it['key']) if drafts else None))
        with open(os.path.join(dst, name), 'w', encoding='utf-8', newline='\n') as fp:
            for o in out: fp.write(json.dumps(o, ensure_ascii=False, separators=(',', ':')) + '\n')
        json.dump(mp, open(os.path.join(dst, name.replace('.jsonl', '.map.json')), 'w'))
        print(f"{name}: {len(out)} textos")

def unpack(src, mapfile, out, base=None):
    mp = {int(k): v for k, v in json.load(open(mapfile)).items()}
    res = {}
    if base:
        for l in open(base, encoding='utf-8'):
            if l.strip(): r = json.loads(l); res[r['key']] = r['en']
    for l in open(src, encoding='utf-8'):
        if not l.strip(): continue
        r = json.loads(l)
        assert r['i'] in mp, f"índice {r['i']} no está en el mapa"
        res[mp[r['i']]] = r['en']
    with open(out, 'w', encoding='utf-8', newline='\n') as fp:
        for k, en in res.items(): fp.write(json.dumps({'key': k, 'en': en}, ensure_ascii=False) + '\n')
    print(f"{out}: {len(res)} textos")

if __name__ == '__main__':
    a = sys.argv[1:]
    opt = lambda f: a[a.index(f) + 1] if f in a else None
    if a[0] == 'pack': pack(a[1], a[2], opt('--drafts'), opt('--model'), opt('--only'))
    elif a[0] == 'unpack': unpack(a[1], a[2], a[3], opt('--base'))
    else: sys.exit(__doc__)
