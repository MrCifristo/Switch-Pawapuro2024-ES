# -*- coding: utf-8 -*-
"""Recupera el japonés de las oraciones completas de My Life (maestro → sección exe_ext).

El maestro solo trae `ko` + `ents` (posiciones de las entradas RELA de cada fragmento). Dos vías:
  A) binario: para cada ent, r_addend (u64 en ent+16) del main ORIGINAL → VA → offset de archivo →
     string terminado en NUL; se concatenan los fragmentos en orden.
  B) escenas: data/마이라이프_대사.json y data/전체대사_재구성.json listan cada oración con su
     japonés y su coreano. Se empareja por texto coreano: sus ent_fpos son coordenadas de la v1.8.0
     (el maestro se portó a 1.15.0, las escenas no), así que no sirven para emparejar.
  Furigana: el binario trae fragmentos `漢字／よみ`; se quita la lectura (base con kanji + lectura
  solo kana). Las escenas ya vienen sin furigana.

Entrada:  $PAWA_ROOT/main (original v1.15.0, MD5 verificado), data/ref/master_ko.json, escenas
Salida:   data/en/exe_ext_jp.jsonl — una línea por registro exe_ext:
          {"i", "ents", "jp", "frags", "ruby", "scene", "pos", "scene_jp_differs", "ko"}
          jp = fragmentos sin furigana concatenados; ruby = [[base, lectura], ...];
          scene/pos = escena y posición (vía B) o null
Valida:   MD5 del main; 100 % de los registros con japonés recuperado (vía A = fuente de verdad);
          la vía B coincide en ≥ 98 % de los casos que cubre. Las diferencias medidas (52/4,581) son
          cambios de texto 1.8.0→1.15.0 o un mismo coreano usado para variantes de estilo de distintos
          personajes; se marcan con "scene_jp_differs" y se usa siempre el japonés del binario.

Uso:
    PAWA_ROOT=~/pawa/ws .venv/bin/python tools/en/recover_ext_jp.py
"""
import os, sys, re, json, struct, hashlib
sys.stdout.reconfigure(encoding='utf-8')
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
MAIN_MD5 = '9164c7dc613bc2a447582ccee64c2256'
SCENES = ('마이라이프_대사.json', '전체대사_재구성.json')
RUBY = re.compile(r'(.*[\u4e00-\u9fff々].*?)／([ぁ-ゖァ-ヺー]+)')

def strip_ruby(frag):
    m = RUBY.fullmatch(frag)
    return (m.group(1), [m.group(1), m.group(2)]) if m else (frag, None)

def main():
    root = os.environ.get('PAWA_ROOT', '.')
    raw = open(os.path.join(root, 'main'), 'rb').read()
    assert hashlib.md5(raw).hexdigest() == MAIN_MD5, "main no es el original v1.15.0"
    u32 = lambda o: struct.unpack_from('<I', raw, o)[0]
    segs = [(u32(0x10), u32(0x14), u32(0x18)), (u32(0x20), u32(0x24), u32(0x28)),
            (u32(0x30), u32(0x34), u32(0x38))]
    def va2fo(va):
        for fo, mo, sz in segs:
            if mo <= va < mo + sz: return va - mo + fo
        return None
    def frag_at(ent):
        va = struct.unpack_from('<Q', raw, ent + 16)[0]
        fo = va2fo(va)
        assert fo is not None, f"ent {ent}: addend 0x{va:x} fuera de segmentos"
        return raw[fo:raw.index(b'\0', fo)].decode('utf-8')

    # vía B: índice coreano → (escena, posición, jp)
    by_ko = {}
    for name in SCENES:
        d = json.load(open(os.path.join(REPO, 'data', name), encoding='utf-8'))
        for sc in d['scenes']:
            for k, s in enumerate(sc['sentences']):
                if s.get('ko'):
                    by_ko.setdefault(s['ko'].strip(), (f"{name.split('.')[0]}#{sc['run_id']}", k, s['jp']))

    m = json.load(open(os.path.join(REPO, 'data', 'ref', 'master_ko.json'), encoding='utf-8'))
    out = os.path.join(REPO, 'data', 'en', 'exe_ext_jp.jsonl')
    n = nb = mism = 0
    with open(out, 'w', encoding='utf-8', newline='\n') as fp:
        for i, x in enumerate(m['exe_ext']):
            frags = [frag_at(e) for e in x['ents']]
            parts = [strip_ruby(f) for f in frags]
            jp = ''.join(b for b, _ in parts)
            ruby = [r for _, r in parts if r]
            hit = by_ko.get(x['ko'].strip())
            scene = pos = None; differs = False
            if hit:
                nb += 1; scene, pos, jp_b = hit
                if jp_b != jp:
                    mism += 1; differs = True
            fp.write(json.dumps({'i': i, 'ents': x['ents'], 'jp': jp, 'frags': frags, 'ruby': ruby,
                                 'scene': scene, 'pos': pos, 'scene_jp_differs': differs, 'ko': x['ko']},
                                ensure_ascii=False) + '\n')
            n += 1
    print(f"exe_ext {n:,} · japonés recuperado (binario) {n:,} · con escena {nb:,} · discrepancias {mism}")
    assert mism <= 0.02 * max(nb, 1), "demasiadas discrepancias entre vías: investigar antes de seguir"
    print(f"→ {out}")

if __name__ == '__main__':
    main()
