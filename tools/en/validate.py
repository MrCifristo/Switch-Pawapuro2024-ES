# -*- coding: utf-8 -*-
"""Validador de traducciones (F4). Biblioteca + CLI.

Entrada:  CLI: uno o más .jsonl de resultados {"key", "en", ...} + data/en/unique.jsonl
          Métricas de fuente: $PAWA_ROOT/rdb_residual.pack (pack propio) sobre el RDB original;
          si no están, el ancho se estima con 22 px por carácter.
          Antes de validar se aplica fit_lines (inserta \n por ancho en originales multilínea).
Salida:   CLI: resumen por código de error y data/en/review/<nombre>.jsonl con las fallidas
          (key, jp, en, errores con el límite exacto) para devolverlas al modelo.
Valida:   por texto (todas sus instancias comparten la clave):
          empty      traducción vacía con japonés no vacío
          chars      solo ASCII imprimible y \\n; prohibidos los reservados { ^ (comillas internas)
          bytes      len(enc(en)) <= maxb-1 (enc: ' → {, " → ^, % suelto → ％), con el maxb más estricto
          specs      mismos especificadores % en el mismo orden
          tags       mismas etiquetas de color <RED>… en el mismo orden
          ids        los identificadores internos ASCII del original (SD_P_EVENTIN, _Left…) aparecen
                     tal cual en la traducción
          lines      no más líneas que el original
          width      con \\n: cada línea <= 24 celdas (1056 px); sin \\n: total <= max(ancho
                     original, 3 líneas) — regla de upstream (ARCHITECTURE §11) en píxeles

Uso:
    PAWA_ROOT=~/pawa/ws .venv/bin/python tools/en/validate.py data/en/out/<lote>.jsonl [...]
"""
import os, sys, re, json, zlib, struct
sys.stdout.reconfigure(encoding='utf-8')
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, 'tools')); sys.path.insert(0, os.path.join(REPO, 'tools', 'en'))

SPEC = re.compile(r'%[-+ #0]*\d*(?:\.\d+)?[hlLqjzt]*[diouxXeEfgGaAcspn%]')   # mismo juego que VERIFY_EXE
TAG = re.compile(r'<[A-Z_]{2,12}>')
IDENT = re.compile(r'[A-Za-z0-9]*_[A-Za-z0-9_]+')
SUBST = {"'": '{', '"': '^'}          # debe coincidir con SUBST_GLYPHS de build_font_pack.py
RESERVED = set(SUBST.values())
CELL = 44                              # ancho de celda FNTS (ancho completo)
LINE_PX = 24 * CELL                    # 24 celdas por línea
SPACE_PX = 12                          # el espacio tiene métrica 0; hueco observado ≈ 1/4 de celda

def enc(text, jp=None):
    """Texto tal como se escribe en el juego. Con jp: todo '%' que no forme uno de los especificadores
    del original (en orden) pasa a '％' (mismo glifo, 3 bytes). Un % suelto ('50% Album' → '% A',
    'Win %') se leería como especificador si el juego pasa el texto por printf; el original usa ％."""
    if jp is not None and '%' in text:
        want, k, pos, out = SPEC.findall(jp), 0, 0, []
        for m in SPEC.finditer(text):
            out.append(text[pos:m.start()].replace('%', '％'))
            if k < len(want) and m.group() == want[k]: out.append(m.group()); k += 1
            else: out.append(m.group().replace('%', '％'))
            pos = m.end()
        text = ''.join(out) + text[pos:].replace('%', '％')
    return ''.join(SUBST.get(c, c) for c in text)

_METRICS = None
def metrics():
    """Avance FNTS (px) por codepoint de ancho completo tras el pack propio; {} si no hay pack."""
    global _METRICS
    if _METRICS is not None: return _METRICS
    _METRICS = {}
    try:
        from rdblib import RDB
        from font_inventory import parse
        root = os.environ.get('PAWA_ROOT', '.')
        R = RDB(root); body = bytearray(R.read_body('COMMON_2D.CHK')); R.close()
        raw = zlib.decompress(open(os.path.join(root, 'rdb_residual.pack'), 'rb').read())
        assert raw[:6] == b'PWRES2'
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
        _METRICS = {cp: met >> 8 for cp, (_, met) in t['recs'].items()}
    except Exception:
        _METRICS = {}
    return _METRICS

def px(text):
    """Ancho en px de una línea: inglés con la métrica proporcional, japonés a celda completa."""
    m = metrics(); w = 0
    for c in text:
        o = ord(c)
        if c == ' ': w += SPACE_PX
        elif 33 <= o < 127: w += m.get(o + 0xFEE0, CELL // 2) if m else CELL // 2
        else: w += m.get(o, CELL) if m else CELL
    return w

def check(unit, en):
    """unit: registro de unique.jsonl. Devuelve lista de errores [{code, msg}]; vacía = válida."""
    jp = unit['jp']; errs = []
    def e(code, msg): errs.append({'code': code, 'msg': msg})
    if not en.strip():
        if jp.strip(): e('empty', 'traducción vacía')
        return errs
    bad = sorted({c for c in en if not (32 <= ord(c) < 127 or c == '\n')})
    if bad: e('chars', f"caracteres no permitidos {''.join(bad)!r}: solo ASCII imprimible (sin tildes, …, comillas tipográficas)")
    if set(en) & RESERVED: e('chars', f"no usar {' '.join(sorted(RESERVED))}: están reservados")
    if unit.get('maxb') is not None:
        nb = len(enc(en, jp).encode('utf-8')); lim = unit['maxb'] - 1
        if nb > lim: e('bytes', f'{nb} bytes, máximo {lim}: acortar {nb - lim}')
    if SPEC.findall(enc(en, jp)) != SPEC.findall(jp):
        e('specs', f'especificadores {SPEC.findall(en)} ≠ original {SPEC.findall(jp)} (mismo orden)')
    if TAG.findall(en) != TAG.findall(jp):
        e('tags', f'etiquetas {TAG.findall(en)} ≠ original {TAG.findall(jp)} (copiar tal cual)')
    lost = [t for t in IDENT.findall(jp) if t not in en]
    if lost: e('ids', f'copiar sin traducir los identificadores internos {lost}')
    jl, el = jp.count('\n') + 1, en.count('\n') + 1
    if el > jl: e('lines', f'{el} líneas, máximo {jl} (como el original)')
    plain = lambda s: TAG.sub('', s)
    if '\n' in jp:
        wide = [i + 1 for i, ln in enumerate(en.split('\n')) if px(plain(ln)) > LINE_PX]
        if wide: e('width', f'líneas {wide} superan 24 celdas ({LINE_PX} px)')
    else:
        lim = max(px(plain(jp)), 3 * LINE_PX); w = px(plain(en))
        if w > lim: e('width', f'{w} px, máximo {lim} px')
    return errs

def fit_lines(unit, en):
    """Inserta los \\n por ancho (decisión F1: los pone el pipeline, no el juego). Solo si el original
    es multilínea: re-envuelve cada párrafo del modelo a <= LINE_PX por línea, entre palabras.
    Si el resultado tiene más líneas que el original, devuelve en sin cambios (lo marcará check)."""
    jp = unit['jp']
    if '\n' not in jp: return en
    out = []
    for para in en.split('\n'):
        line = ''
        for word in para.split(' '):
            cand = word if not line else line + ' ' + word
            if line and px(TAG.sub('', cand)) > LINE_PX:
                out.append(line); line = word
            else:
                line = cand
        out.append(line)
    res = '\n'.join(out)
    return res if res.count('\n') <= jp.count('\n') else en

def load_unique():
    return {u['key']: u for u in map(json.loads, open(os.path.join(REPO, 'data', 'en', 'unique.jsonl'), encoding='utf-8'))}

def main():
    paths = [a for a in sys.argv[1:] if not a.startswith('--')]
    assert paths, "uso: validate.py <resultados.jsonl> [...]"
    uniq = load_unique()
    from collections import Counter
    for p in paths:
        rows = [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]
        codes = Counter(); failed = []; unknown = 0
        for r in rows:
            u = uniq.get(r['key'])
            if not u: unknown += 1; continue
            errs = check(u, fit_lines(u, r.get('en', '')))
            for x in errs: codes[x['code']] += 1
            if errs: failed.append({'key': r['key'], 'jp': u['jp'], 'en': r.get('en', ''), 'maxb': u.get('maxb'), 'errors': errs})
        ok = len(rows) - len(failed) - unknown
        print(f"{os.path.basename(p)}: {ok}/{len(rows)} válidas ({ok / max(len(rows), 1):.0%})"
              f"{f' · {unknown} claves desconocidas' if unknown else ''} · errores {dict(codes)}")
        if failed:
            out = os.path.join(REPO, 'data', 'en', 'review', os.path.basename(p))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, 'w', encoding='utf-8', newline='\n') as fp:
                for f in failed: fp.write(json.dumps(f, ensure_ascii=False) + '\n')
            print(f"   → {out}")

if __name__ == '__main__':
    main()
