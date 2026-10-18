# -*- coding: utf-8 -*-
"""Lotes de traducción (F4): selecciona textos de unique.jsonl y los empaqueta con contexto y glosario.

Entrada:  data/en/unique.jsonl, glossary/{abilities,terms,names}.tsv
          --sample <nombre>   muestra estratificada fija (semilla 7) para evaluar modelos: 300 textos
          --block <nombre>    bloque de traducción (BLOCKS: ui1, exe1, dlg1): genera <nombre>_sonnet/
                              (interfaz) y <nombre>_haiku/ (frases y multilínea), según el reparto de F4
          data/전체대사_재구성.json   escenas del exe (exe1/dlg1 excluyen los fragmentos)
          --size N            textos por lote (100)
Salida:   data/en/batches/<nombre>/batch_NNN.jsonl — un texto por línea:
            key, jp, maxb (bytes máx. o null), lines (líneas del original), specs, tags, kind
            (estrato), ctx (contexto del primer uso: vecinos, escena o archivo), ruby (lecturas),
            gloss ([[jp, en, en_short], ...] entradas del glosario contenidas en el jp)
Valida:   claves únicas; cada estrato con los textos pedidos (si faltan, avisa con el conteo real);
          un bloque no repite claves ya traducidas en data/en/out/<otros bloques>.

Uso:
    .venv/bin/python tools/en/make_batches.py --sample eval
    .venv/bin/python tools/en/make_batches.py --block ui1
"""
import os, sys, re, json, random, glob
sys.stdout.reconfigure(encoding='utf-8')
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TAG = re.compile(r'<[A-Z_]{2,12}>')
END = re.compile(r'[。！？]')

STRATA = [  # (nombre, n, filtro) — en orden; un texto cuenta solo en el primer estrato que cumple
    ('tags',      10, lambda u: bool(TAG.search(u['jp']))),
    ('specs',     30, lambda u: bool(u['specs'])),
    ('multiline', 30, lambda u: u['lines'] > 1),
    ('mylife',    40, lambda u: 'exe_ext' in u['sections']),
    ('ability',   20, lambda u: bool(re.search(r'「[^」]{1,16}」(?:を習得|のコツ|経験値)', u['jp']))),
    ('ui_rdb',    60, lambda u: u['sections'] == ['rdb'] and len(u['jp']) <= 20),
    ('label_exe', 50, lambda u: 'exe' in u['sections'] and len(u['jp']) <= 8 and not END.search(u['jp'])),
    ('sentence',  60, lambda u: 'exe' in u['sections'] and len(u['jp']) >= 12 and END.search(u['jp'])),
]

def files_by_key():
    fk = {}
    for l in open(os.path.join(REPO, 'data', 'en', 'units.jsonl'), encoding='utf-8'):
        u = json.loads(l)
        fk.setdefault(u['key'], set()).add(u['ctx'].get('file') if u['section'] == 'rdb' else u['section'])
    return fk

# Bloques (orden de F4). ui1 = textos que aparecen en alguna pantalla de menú del RDB (sin diccionario de
# nombres ni datos de jugadores); si también están en el exe, se traducen allí igual (misma clave)
_SCENES = None
def scenes():
    """(fragmentos, oraciones de conversación de un solo fragmento) de data/전체대사_재구성.json."""
    global _SCENES
    if _SCENES is None:
        frag, convo = set(), set()
        for sc in json.load(open(os.path.join(REPO, 'data', '전체대사_재구성.json'), encoding='utf-8'))['scenes']:
            for s in sc['sentences']:
                if s['n_frag'] > 1: frag.update(f['jp'] for f in s['frags'])
                elif s.get('convo'): convo.add(s['jp'])
        _SCENES = frag, convo
    return _SCENES
def exe_plain(u):   # del exe, sin My Life ni piezas de frases fragmentadas (diseño propio, EN_FRAGMENTS.md)
    s = set(u['sections'])
    return bool(s & {'exe', 'exe_pool'}) and 'exe_ext' not in s and u['jp'] not in scenes()[0]
BLOCKS = {
    'ui1': lambda u, files: any(f and f.endswith('.CHK') and not f.startswith(('NAME', 'SEN'))
                                for f in files),
    # exe1: interfaz y descripciones del exe · dlg1: conversaciones del exe de un solo fragmento
    'exe1': lambda u, files: exe_plain(u) and u['jp'] not in scenes()[1],
    'dlg1': lambda u, files: exe_plain(u) and u['jp'] in scenes()[1],
}
def is_dialog(u): return u['lines'] > 1 or bool(END.search(u['jp'])) or len(u['jp']) >= 20

def load_gloss():
    g = []
    for name in ('abilities', 'terms', 'names'):
        rows = [l.rstrip('\n').split('\t') for l in open(os.path.join(REPO, 'glossary', name + '.tsv'), encoding='utf-8')
                if l.strip() and not l.startswith('#')]
        hdr = rows[0]
        for v in rows[1:]:
            d = dict(zip(hdr, v))
            if len(d['jp']) >= 2: g.append((d['jp'], d['en'], d.get('en_short') or d['en']))
    g.sort(key=lambda x: -len(x[0]))          # los más largos primero
    return g

def gloss_hits(jp, gloss):
    hits, rest = [], jp
    for j, en, sh in gloss:
        if j in rest:
            hits.append([j, en, sh]); rest = rest.replace(j, '\0')
    return hits

def item(u, kind, gloss):
    ctx = u['ctx'][0] if u['ctx'] else {}
    return {'key': u['key'], 'jp': u['jp'], 'maxb': u['maxb'], 'lines': u['lines'], 'specs': u['specs'],
            'tags': TAG.findall(u['jp']), 'kind': kind,
            'ctx': {k: v for k, v in ctx.items() if k in ('prev', 'next', 'scene', 'file') and v},
            'ruby': ctx.get('ruby') or [], 'gloss': gloss_hits(u['jp'], gloss)}

def write(items, out, size):
    os.makedirs(out, exist_ok=True)
    for b in range(0, len(items), size):
        p = os.path.join(out, f'batch_{b // size + 1:03d}.jsonl')
        with open(p, 'w', encoding='utf-8', newline='\n') as fp:
            for it in items[b:b + size]: fp.write(json.dumps(it, ensure_ascii=False) + '\n')

def main():
    args = sys.argv[1:]
    name = args[args.index('--sample') + 1] if '--sample' in args else None
    block = args[args.index('--block') + 1] if '--block' in args else None
    size = int(args[args.index('--size') + 1]) if '--size' in args else 100
    assert name or block, "uso: make_batches.py --sample <nombre> | --block <nombre> [--size N]"
    uniq = [json.loads(l) for l in open(os.path.join(REPO, 'data', 'en', 'unique.jsonl'), encoding='utf-8')]
    gloss = load_gloss()
    from collections import Counter
    if block:
        fk = files_by_key()
        done = set()
        for p in glob.glob(os.path.join(REPO, 'data', 'en', 'out', '*', '*.jsonl')):
            if f'{os.sep}eval' in p: continue
            for l in open(p, encoding='utf-8'):
                if l.strip() and '"key"' in l: done.add(json.loads(l)['key'])
        sel = [u for u in uniq if u['key'] not in done and BLOCKS[block](u, fk.get(u['key'], set()))]
        dia = [item(u, 'dialog', gloss) for u in sel if is_dialog(u)]
        ui = [item(u, 'ui_rdb', gloss) for u in sel if not is_dialog(u)]
        for lst, sub in ((ui, 'sonnet'), (dia, 'haiku')):
            write(lst, os.path.join(REPO, 'data', 'en', 'batches', f'{block}_{sub}'), size)
            print(f"{block}_{sub}: {len(lst)} textos en {(len(lst) + size - 1) // size} lotes")
        return
    rnd = random.Random(7)
    taken, items = set(), []
    for sname, n, f in STRATA:
        pool = [u for u in uniq if u['key'] not in taken and f(u)]
        pick = rnd.sample(pool, min(n, len(pool)))
        if len(pick) < n: print(f"  ⚠ {sname}: {len(pick)}/{n} disponibles")
        for u in pick:
            taken.add(u['key']); items.append(item(u, sname, gloss))
    rnd.shuffle(items)
    assert len({i['key'] for i in items}) == len(items)
    out = os.path.join(REPO, 'data', 'en', 'batches', name)
    write(items, out, size)
    print(f"{len(items)} textos en {(len(items) + size - 1) // size} lotes → {out}  {dict(Counter(i['kind'] for i in items))}")
    print(f"con glosario: {sum(1 for i in items if i['gloss'])} · con maxb: {sum(1 for i in items if i['maxb'])}")

if __name__ == '__main__':
    main()
