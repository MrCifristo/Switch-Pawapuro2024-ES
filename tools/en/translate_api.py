# -*- coding: utf-8 -*-
"""Traducción por la API de Anthropic con Message Batches (F4): mismos lotes compactos y mismo prompt
que los subagentes, a mitad de precio.

Entrada:  submit: uno o más directorios de lotes compactos data/en/batches/<bloque>_<modelo>_c/ o
                  <bloque>_retry_<N>_<modelo>_c/ (el modelo y la ronda salen del nombre) — ver compact.py
                  y collect.py; prompt de sistema: docs/EN_TRANSLATOR.md (desde "You are translating")
                  [--out <dir>]  destino (por defecto data/en/out/<bloque>/)
                  [--only batch_001,batch_002]  solo esos lotes · [--force] reenvía aunque ya haya salida
                  [--effort low|medium|high|xhigh|max]  sustituye el esfuerzo del modelo
          fetch/wait: id del batch (o "last"); el estado está en data/en/api/<id>.json
          status: sin argumentos lista los batches registrados
          Clave: ANTHROPIC_API_KEY del entorno o de .env (no se imprime)
Salida:   <out>/<lote>.<modelo>.jsonl (ronda 0) o <out>/retry<N>_<lote>.<modelo>.jsonl — líneas
          {"i", "en"}, lo que collect.py espera
          data/en/api/<id>.json: peticiones, destino de cada una, uso de tokens y costo (precio Batch)
Valida:   la salida sigue un esquema JSON (structured outputs); cada "i" existe en el lote y no se
          repite; avisa de los que faltan. Las peticiones cortadas (max_tokens), rechazadas (refusal)
          o con error no escriben archivo: se listan para reenviarlas. Las reglas de texto las valida
          después collect.py (validate.check) y genera los reintentos.

Modelos (EN_MODEL_EVAL.md): sonnet → claude-sonnet-5-5 esfuerzo high (interfaz/etiquetas), haiku →
claude-haiku-5-5 esfuerzo medium (diálogos). Sin fallbacks del servidor: la Batch API no los admite.

Uso:
    .venv/bin/python tools/en/translate_api.py submit data/en/batches/ui2_sonnet_c data/en/batches/ui2_haiku_c
    .venv/bin/python tools/en/translate_api.py wait last        # sondea cada 60 s y descarga
    .venv/bin/python tools/en/translate_api.py status
    PAWA_ROOT=~/pawa/ws .venv/bin/python tools/en/collect.py ui2
"""
import os, sys, re, json, glob, time
sys.stdout.reconfigure(encoding='utf-8')
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
API_DIR = os.path.join(REPO, 'data', 'en', 'api')

MODELS = {   # alias → (modelo, esfuerzo, $/M entrada, $/M salida con descuento Batch)
    'sonnet': ('claude-sonnet-5-5', 'high', 1.00, 5.00),
    'haiku':  ('claude-haiku-5-5', 'medium', 0.05, 0.25),
}
MAX_TOKENS = 64000   # los reintentos en xhigh superan 32k de razonamiento por lote
SCHEMA = {
    'type': 'object',
    'properties': {'items': {'type': 'array', 'items': {
        'type': 'object',
        'properties': {'i': {'type': 'integer'}, 'en': {'type': 'string'}},
        'required': ['i', 'en'], 'additionalProperties': False}}},
    'required': ['items'], 'additionalProperties': False,
}
API_NOTE = """

## API output

The batch comes in the user message in compact format. Return a JSON object
`{"items": [{"i": 1, "en": "..."}, ...]}` with exactly one entry per input line, same order, same `i`.
A line break inside `en` is the two characters `\\n` in JSON, as in the input.

Before you answer, check every item that has `max`: count the characters of your `en` (letters,
spaces, punctuation and tags like `<RED>` all count) and rewrite it until it is at most `max`. Names
and words that do not fit are shortened (`Katsuhiro` in max 5 → `Katsu`, `High School` → `HS`).
Items with `ln` keep at most that many lines: put the `\\n` where the original has them."""

def load_key():
    if os.environ.get('ANTHROPIC_API_KEY'): return
    p = os.path.join(REPO, '.env')
    if os.path.exists(p):
        for l in open(p, encoding='utf-8'):
            k, _, v = l.strip().partition('=')
            if k == 'ANTHROPIC_API_KEY' and v: os.environ[k] = v.strip().strip('"\'')
    assert os.environ.get('ANTHROPIC_API_KEY'), "falta ANTHROPIC_API_KEY (entorno o .env)"

def client():
    load_key()
    import anthropic
    return anthropic.Anthropic()

def system_prompt():
    txt = open(os.path.join(REPO, 'docs', 'EN_TRANSLATOR.md'), encoding='utf-8').read()
    return txt[txt.index('You are translating'):].rstrip() + API_NOTE

def parse_dir(d):
    """<bloque>_<modelo>_c o <bloque>_retry_<N>_<modelo>_c → (bloque, ronda, modelo)."""
    name = os.path.basename(os.path.normpath(d))
    m = re.match(r'(.+?)_(?:retry_(\d+)_)?(sonnet|haiku)_c$', name)
    assert m, f"{name}: se espera <bloque>_<modelo>_c o <bloque>_retry_<N>_<modelo>_c"
    return m.group(1), int(m.group(2) or 0), m.group(3)

def out_name(batch, rnd, model):
    return (f'retry{rnd}_' if rnd else '') + f'{batch}.{model}.jsonl'

def submit(dirs, out=None, only=None, force=False, effort_override=None):
    from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
    from anthropic.types.messages.batch_create_params import Request
    system = [{'type': 'text', 'text': system_prompt(), 'cache_control': {'type': 'ephemeral'}}]
    reqs, meta = [], {}
    for d in dirs:
        block, rnd, model = parse_dir(d)
        mid, effort = MODELS[model][:2]
        effort = effort_override or effort
        odir = out or os.path.join(REPO, 'data', 'en', 'out', block)
        for p in sorted(glob.glob(os.path.join(d, 'batch_*.jsonl'))):
            batch = os.path.basename(p)[:-6]
            if only and batch not in only: continue
            dst = os.path.join(odir, out_name(batch, rnd, model))
            if os.path.exists(dst) and not force: continue
            lines = [l for l in open(p, encoding='utf-8').read().splitlines() if l.strip()]
            cid = f'{block}-r{rnd}-{model}-{batch}'[:64]
            assert cid not in meta, f"custom_id repetido: {cid}"
            meta[cid] = {'src': os.path.relpath(p, REPO), 'dst': os.path.relpath(dst, REPO),
                         'model': model, 'effort': effort, 'n': len(lines)}
            reqs.append(Request(custom_id=cid, params=MessageCreateParamsNonStreaming(
                model=mid, max_tokens=MAX_TOKENS, system=system,
                output_config={'effort': effort, 'format': {'type': 'json_schema', 'schema': SCHEMA}},
                messages=[{'role': 'user', 'content': 'Translate this batch:\n\n' + '\n'.join(lines)}])))
    if not reqs:
        print("nada que enviar (todas las salidas existen; --force para reenviar)"); return
    b = client().messages.batches.create(requests=reqs)
    os.makedirs(API_DIR, exist_ok=True)
    state = {'id': b.id, 'created': time.strftime('%Y-%m-%d %H:%M:%S'), 'requests': meta}
    json.dump(state, open(os.path.join(API_DIR, b.id + '.json'), 'w'), ensure_ascii=False, indent=1)
    from collections import Counter
    print(f"{b.id}: {len(reqs)} peticiones, {sum(m['n'] for m in meta.values()):,} textos "
          f"{dict(Counter(m['model'] for m in meta.values()))}")

def state_path(bid):
    if bid == 'last':
        ps = sorted(glob.glob(os.path.join(API_DIR, 'msgbatch_*.json')), key=os.path.getmtime)
        assert ps, "no hay batches registrados"
        return ps[-1]
    return os.path.join(API_DIR, bid + '.json')

def status():
    c = client()
    for p in sorted(glob.glob(os.path.join(API_DIR, 'msgbatch_*.json')), key=os.path.getmtime):
        st = json.load(open(p)); b = c.messages.batches.retrieve(st['id'])
        rc = b.request_counts
        print(f"{st['id']} {st['created']} {b.processing_status:11} ok {rc.succeeded} err {rc.errored} "
              f"proc {rc.processing} exp {rc.expired} · {'descargado' if 'fetched' in st else '-'}")

def fetch(bid, wait=False):
    path = state_path(bid); st = json.load(open(path)); c = client()
    while True:
        b = c.messages.batches.retrieve(st['id'])
        if b.processing_status == 'ended': break
        if not wait:
            print(f"{st['id']}: {b.processing_status}, en proceso {b.request_counts.processing}"); return
        print(f"  {time.strftime('%H:%M:%S')} en proceso {b.request_counts.processing}/{len(st['requests'])}", flush=True)
        time.sleep(60)
    tok = {m: [0, 0, 0, 0] for m in MODELS}     # entrada, caché leída, caché escrita, salida
    bad, written, missing = [], 0, 0
    for r in c.messages.batches.results(st['id']):
        m = st['requests'][r.custom_id]
        if r.result.type != 'succeeded':
            bad.append((r.custom_id, r.result.type)); continue
        msg = r.result.message; u = msg.usage; t = tok[m['model']]
        t[0] += u.input_tokens; t[1] += u.cache_read_input_tokens or 0
        t[2] += u.cache_creation_input_tokens or 0; t[3] += u.output_tokens
        if msg.stop_reason != 'end_turn':
            bad.append((r.custom_id, msg.stop_reason)); continue
        items = json.loads(next(b.text for b in msg.content if b.type == 'text'))['items']
        valid_i = set(range(1, m['n'] + 1)); seen = set(); rows = []
        for it in items:
            if it['i'] in valid_i and it['i'] not in seen:
                seen.add(it['i']); rows.append(it)
        if len(seen) < m['n']:
            missing += m['n'] - len(seen)
            print(f"  ⚠ {r.custom_id}: faltan {m['n'] - len(seen)} de {m['n']}")
        dst = os.path.join(REPO, m['dst']); os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, 'w', encoding='utf-8', newline='\n') as fp:
            for it in rows: fp.write(json.dumps({'i': it['i'], 'en': it['en']}, ensure_ascii=False) + '\n')
        written += 1
    cost = 0.0
    for mdl, (i, cr, cw, o) in tok.items():
        if not any((i, cr, cw, o)): continue
        pin, pout = MODELS[mdl][2:]
        c_m = (i + cr * 0.1 + cw * 1.25) * pin / 1e6 + o * pout / 1e6
        cost += c_m
        print(f"  {mdl}: entrada {i:,} (+caché leída {cr:,}, escrita {cw:,}) · salida {o:,} · ${c_m:.2f}")
    st['fetched'] = time.strftime('%Y-%m-%d %H:%M:%S')
    st['usage'] = tok; st['cost_usd'] = round(cost, 4); st['failed'] = bad
    json.dump(st, open(path, 'w'), ensure_ascii=False, indent=1)
    print(f"{st['id']}: {written} archivos escritos · faltantes {missing} · fallidas {len(bad)} · ${cost:.2f}")
    for cid, why in bad: print(f"  ✗ {cid}: {why} ({st['requests'][cid]['src']})")

def main():
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    opt = lambda f: a[a.index(f) + 1] if f in a else None
    if a[0] == 'submit':
        dirs = [x for i, x in enumerate(a[1:], 1) if not x.startswith('--') and a[i - 1] not in ('--out', '--only', '--effort')]
        only = set(opt('--only').split(',')) if opt('--only') else None
        submit(dirs, opt('--out'), only, '--force' in a, opt('--effort'))
    elif a[0] == 'fetch': fetch(a[1] if len(a) > 1 else 'last')
    elif a[0] == 'wait': fetch(a[1] if len(a) > 1 else 'last', wait=True)
    elif a[0] == 'status': status()
    else: sys.exit(__doc__)

if __name__ == '__main__':
    main()
