# -*- coding: utf-8 -*-
"""Unidades de traducción (F2): un registro por slot del maestro + lista deduplicada por japonés.

Entrada:  data/ref/master_ko.json, data/en/exe_ext_jp.jsonl (tools/en/recover_ext_jp.py),
          escenas data/마이라이프_대사.json y data/전체대사_재구성.json (contexto de exe_ext)
Salida:   data/en/units.jsonl   una línea por registro:
            id        "exe:<off>" | "pool:<off>" | "ext:<i>" | "rdb:<file>:<off>"
            section   exe | exe_pool | exe_ext | rdb
            jp        texto fuente (japonés; en exe_ext sin furigana)
            key       clave de deduplicación (sha1 del jp, 12 hex)
            maxb      bytes disponibles en el slot (exe/rdb); null en exe_pool/exe_ext (pools globales)
            shadowed  true si es un exe con gemelo en exe_pool: en pantalla se ve el pool, el exe
                      recibe el mismo texto recortado por el builder
            lines     número de líneas del original (\\n + 1)
            specs     especificadores % en orden
            ko        referencia coreana (solo contexto secundario)
            ctx       {"prev", "next"} vecinos (orden del binario / del CHK / de la escena), y en
                      exe_ext "scene", "n_frag", "ruby"
          data/en/unique.jsonl  una línea por japonés distinto (lo que se traduce):
            key, jp, n (instancias), maxb (mínimo de los slots que limitan; null si ninguno),
            sections, lines, specs, ids (hasta 5), ctx (hasta 3 contextos)
          data/en/units_stats.json  conteos (totales, únicos, excluidos) por sección
Valida:   cada jp no vacío; especificadores idénticos entre instancias de una misma clave;
          los registros sin japonés, con bytes de control, tabuladores, alfabetos ajenos al juego o
          kanji sueltos pegados a un espacio (basura binaria del RDB) se excluyen y se cuentan;
          100 % de exe_ext con japonés.

Uso:
    .venv/bin/python tools/en/build_units.py
"""
import os, sys, re, json, hashlib
from collections import defaultdict, Counter
sys.stdout.reconfigure(encoding='utf-8')
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = lambda *p: os.path.join(REPO, 'data', *p)

JP = re.compile(r'[぀-ヿ一-鿿！-～　-〿]')
CTRL = re.compile(r'[\x00-\x08\x0b-\x1f\x7f]')
SPEC = re.compile(r'%[-+ #0]*\d*(?:\.\d+)?[hlLqjzt]*[diouxXeEfgGcspn%]')
CTX_LEN = 60

def key_of(jp): return hashlib.sha1(jp.encode('utf-8')).hexdigest()[:12]
def short(s): return None if s is None else s[:CTX_LEN]
# Caracteres que aparecen en texto real del juego: ASCII, \n, puntuación CJK, kana, kanji, ancho
# completo y símbolos comunes (○◎×★♪→…). Todo lo demás (tabuladores, armenio, etc.) delata
# bytes binarios del RDB detectados como texto por error.
REAL = re.compile(r'[\x20-\x7e\n\u2000-\u27ff\u3000-\u30ff\u4e00-\u9fff\uff00-\uffef]+')
LONE = re.compile(r'^\s?[\u4e00-\u9fff]\s?$')       # un kanji suelto pegado a un espacio
TAGS = re.compile(r'<[A-Z_]{2,12}>')
def junk(jp):
    t = TAGS.sub('', jp)
    return (not REAL.fullmatch(t)) or (LONE.match(t) and ' ' in t) or \
        bool(re.search(r'[<>$@][\u4e00-\u9fff]|[\u4e00-\u9fff][<>$@]', t))
def translatable(jp, rdb=False):
    """rdb=True aplica además el filtro de basura binaria (solo el RDB tiene falsos strings)."""
    return bool(jp) and JP.search(jp) and not CTRL.search(jp) and not (rdb and junk(jp))

def main():
    m = json.load(open(D('ref', 'master_ko.json'), encoding='utf-8'))
    ext = [json.loads(l) for l in open(D('en', 'exe_ext_jp.jsonl'), encoding='utf-8')]
    scenes = {}
    for name in ('마이라이프_대사.json', '전체대사_재구성.json'):
        for sc in json.load(open(D(name), encoding='utf-8'))['scenes']:
            scenes[f"{name.split('.')[0]}#{sc['run_id']}"] = [s['jp'] for s in sc['sentences']]

    units, excluded = [], Counter()
    pool_offs = {r['off'] for r in m['exe_pool']}
    exe_sorted = sorted(m['exe'], key=lambda r: r['off'])
    exe_jp = {r['off']: r['jp'] for r in m['exe']}

    def add(uid, section, jp, maxb, ko, ctx, shadowed=False):
        if not translatable(jp, rdb=section == 'rdb'):
            excluded[section] += 1; return
        units.append({'id': uid, 'section': section, 'jp': jp, 'key': key_of(jp), 'maxb': maxb,
                      'shadowed': shadowed, 'lines': jp.count('\n') + 1, 'specs': SPEC.findall(jp),
                      'ko': ko, 'ctx': ctx})

    for k, r in enumerate(exe_sorted):
        prev = exe_sorted[k - 1]['jp'] if k else None
        nxt = exe_sorted[k + 1]['jp'] if k + 1 < len(exe_sorted) else None
        add(f"exe:{r['off']}", 'exe', r['jp'], r['maxb'], r['ko'],
            {'prev': short(prev), 'next': short(nxt)}, shadowed=r['off'] in pool_offs)
    for r in m['exe_pool']:
        add(f"pool:{r['off']}", 'exe_pool', exe_jp[r['off']], None, r['ko'], {'twin': f"exe:{r['off']}"})
    for x in ext:
        sc = scenes.get(x['scene']) if x['scene'] else None
        prev = sc[x['pos'] - 1] if sc and x['pos'] > 0 else None
        nxt = sc[x['pos'] + 1] if sc and x['pos'] + 1 < len(sc) else None
        add(f"ext:{x['i']}", 'exe_ext', x['jp'], None, x['ko'],
            {'prev': short(prev), 'next': short(nxt), 'scene': x['scene'],
             'n_frag': len(x['ents']), 'ruby': x['ruby']})
    byfile = defaultdict(list)
    for r in m['rdb']: byfile[r['file']].append(r)
    for f, rs in byfile.items():
        rs.sort(key=lambda r: r['off'])
        for k, r in enumerate(rs):
            prev = rs[k - 1]['jp'] if k else None
            nxt = rs[k + 1]['jp'] if k + 1 < len(rs) else None
            add(f"rdb:{f}:{r['off']}", 'rdb', r['jp'], r['maxb'], r['ko'],
                {'file': f, 'prev': short(prev), 'next': short(nxt)})

    assert sum(1 for u in units if u['section'] == 'exe_ext') == len(ext), "exe_ext incompleto"

    groups = defaultdict(list)
    for u in units: groups[u['key']].append(u)
    uniq = []
    for key, us in groups.items():
        specs = {tuple(u['specs']) for u in us}
        assert len(specs) == 1, f"{key}: especificadores distintos entre instancias"
        limits = [u['maxb'] for u in us if u['maxb'] is not None and not u['shadowed']]
        uniq.append({'key': key, 'jp': us[0]['jp'], 'n': len(us),
                     'maxb': min(limits) if limits else None,
                     'sections': sorted({u['section'] for u in us}),
                     'lines': us[0]['lines'], 'specs': us[0]['specs'],
                     'ids': [u['id'] for u in us[:5]],
                     'ctx': [u['ctx'] for u in us[:3]]})

    with open(D('en', 'units.jsonl'), 'w', encoding='utf-8', newline='\n') as fp:
        for u in units: fp.write(json.dumps(u, ensure_ascii=False) + '\n')
    with open(D('en', 'unique.jsonl'), 'w', encoding='utf-8', newline='\n') as fp:
        for u in uniq: fp.write(json.dumps(u, ensure_ascii=False) + '\n')

    st = {'units': len(units), 'unique': len(uniq), 'excluded': dict(excluded),
          'by_section': {}, 'unique_chars_jp': sum(len(u['jp']) for u in uniq),
          'unique_with_maxb': sum(1 for u in uniq if u['maxb'] is not None),
          'unique_multiline': sum(1 for u in uniq if u['lines'] > 1),
          'unique_with_specs': sum(1 for u in uniq if u['specs'])}
    for sec in ('exe', 'exe_pool', 'exe_ext', 'rdb'):
        us = [u for u in units if u['section'] == sec]
        st['by_section'][sec] = {'units': len(us), 'unique_jp': len({u['key'] for u in us}),
                                 'chars_jp_unique': sum(len(j) for j in {u['jp'] for u in us})}
    json.dump(st, open(D('en', 'units_stats.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(st, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
