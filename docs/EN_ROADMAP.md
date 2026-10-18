# Roadmap — Traducción al inglés de Pawapuro 2024-2025
> Plan por fases · Proyecto personal de Milton
> Estado: F0–F3 cerradas (2026-10-17) · F4 siguiente · Actualizado: octubre 2026

## 1. Contexto

Cada fase cierra con algo verificable en emulador antes de pasar a la siguiente. Las fases
0–2 no traducen nada: existen para eliminar riesgos técnicos (fuente, pipeline, texto
fuente) antes de invertir en traducción masiva.

## 2. Alcance

**Incluido:** menús, opciones, ayuda, habilidades, logros, datos de jugadores/equipos (RDB),
My Life (oraciones completas) y diálogos de eventos de Success/Pennant hasta donde permita
el método actual.

**Excluido por ahora:**

- Texto horneado en imágenes (texturas).
- Diálogos con ramificación condicional que upstream no logró reconstruir (punto de entrada
  en bytecode de eventos). Quedan fragmentados; se evalúan después de la Fase 5.
- Port a Pawapuro 2026-2027.
- Publicación del parche.

## 3. Fases

### F0 — Setup y reproducción

1. Verificar MD5 de los 4 archivos del dump.
2. `SETUP_WORKSPACE.py <ws> --orig <dump> --link`.
3. Copiar el maestro coreano a `data/ref/master_ko.json` (referencia inmutable).
4. Build coreano sin cambios: `BUILD_EXE.py` y `BUILD_RDB_FROM_MASTER.py --fresh`.
5. Correr `VERIFY_EXE.py` y `VERIFY_RDB.py`.
6. Cargar el resultado en emulador y llegar al menú principal.

**Cierre:** `inject_out/main-built` con MD5 `feff0c268e9835d14c15a25e5409678f` y el juego
en coreano arrancando en emulador. Si el MD5 no coincide, no se avanza.

### F1 — Build identidad + inventario de fuente

1. **Maestro identidad:** generar un maestro donde `ko = jp` en `exe` y `rdb`; `exe_pool`
   con el `jp` completo de su gemelo en `exe`; `exe_ext` con el japonés reconstruido (sale
   de F2, así que en F1 se prueba con `BUILD_EXE.py --no-mylife`).
2. Build con `--no-residual`. Esperado: el juego se ve en japonés original y funciona.
   Esto valida el maestro propio sin depender de la traducción.
3. **Inventario de glifos:** con `tools/_uncdfont_dump.py` (o equivalente en `tools/en/`),
   listar los codepoints de `COMMON_2D` y `COMMON_2D_2ND` y reportar qué ASCII (32–126) y
   qué puntuación latina existen. En el texto fuente aparecen A–Z y casi todas las
   minúsculas, pero no j, q ni z: confirmar en la tabla, no por inferencia.
4. **Piloto visual:** traducir a mano ~50 strings de menú principal y opciones, compilar,
   capturar pantallas. Revisar: medio ancho real del ASCII, espacios, mayúsculas/minúsculas,
   apóstrofe, comillas, guion.
5. Si faltan glifos: diseñar `data/en/latin_to_kanji.tsv` (glifo latino → celda de kanji
   poco usado) y el pack de fuente propio, replicando el método de `BUILD_FONT_2ND.py`.

**Cierre:** build identidad jugable + reporte de glifos + capturas del piloto aprobadas por
Milton.

**Resultado (2026-10-17):** cerrada. Fuente proporcional (`docs/EN_FONT.md`), apóstrofe/comillas
con glifos sustitutos, piloto de 88 textos (`data/en/f1_pilot.json`) en barra del menú, botones del
RDB (`VERSUS.CHK`, `LIFE_TITLE.CHK`) y diálogos. Salto de línea: el pipeline inserta los `\n`.
Hallazgos que cambian el plan: los botones de menú viven en el RDB (un CHK por pantalla) y hay
frases armadas por fragmentos (p. ej. `マイライフ` + `のヘルプをみますか？`).

### F2 — Unidades de traducción

1. Recuperar el japonés de `exe_ext` (el maestro solo trae `ko` + `ents`):
   - Coincidencia por texto coreano contra `data/마이라이프_대사.json` y
     `data/전체대사_재구성.json` → cubre 4,581 de 5,243 (medido).
   - Los 662 restantes: reconstruir leyendo el `main` original v1.15.0. Para cada `ent`,
     leer el `r_addend` (entrada RELA + 16, 8 bytes), convertir VA → offset de archivo,
     leer el string terminado en NUL y concatenar en orden.
   - Validar: las dos vías deben coincidir en los casos que ambas cubren.
2. `exe_pool`: el japonés es el `jp` del registro `exe` con el mismo `off` (34,575/34,575).
3. Generar `data/en/units.jsonl`, una línea por unidad: `id`, `section`, `jp`, `maxb`,
   referencia `ko`, contexto (escena, unidad anterior/siguiente), número de líneas del
   original, especificadores encontrados, y gemelos `exe`/`exe_pool`.
4. Deduplicar por `jp` para traducir cada string único una sola vez.

**Cierre:** `units.jsonl` con 100% del japonés recuperado y reporte de conteos
(totales y únicos por sección).

**Resultado (2026-10-17):** cerrada. `tools/en/recover_ext_jp.py` (japonés de `exe_ext` desde el
binario, 5,243/5,243; furigana `漢字／よみ` separada; cruce por coreano con escenas 4,581, 52
variantes de estilo/versión) y `tools/en/build_units.py` (`units.jsonl` 276,236 unidades,
`unique.jsonl` 216,432 japoneses distintos, 2.37 M caracteres; 1,586 registros basura del RDB
excluidos). Conteos en `data/en/units_stats.json`.
Las coordenadas `ent_fpos` de las escenas son de la v1.8.0: no sirven para emparejar.

### F3 — Glosario y guía de estilo

1. `glossary/abilities.tsv`: habilidades especiales. No hay hoja comunitaria pública (búsqueda
   2026-10-17; la wiki de MLB Power Pros bloquea acceso automático): la lista sale del propio juego
   (tablas de punteros del main + patrones de texto), 523 entradas con `en` y `en_short`.
2. `glossary/terms.tsv`: posiciones, estadísticas, rangos, nombres de modos (Success,
   My Life, Pennant, Eikan Nine, Pawafes), menús recurrentes.
3. `glossary/names.tsv`: romanización Hepburn para personajes ficticios; jugadores reales de
   NPB con la romanización oficial de su club cuando exista.
4. `docs/EN_STYLE.md`: inglés estadounidense, tono, honoríficos (decisión de Milton),
   abreviaturas permitidas en menús, cómo acortar.

**Cierre:** glosario revisado por Milton antes de la traducción masiva.

**Resultado (2026-10-17):** cerrada. Milton revisó las 668 entradas en una página de revisión
(artifact): 666 aprobadas, 2 ajustadas (`粘り打ち` → *Tough Out*; protagonista por defecto
`パワプロ` → *Pijudo*, la marca sigue *Pawapuro*). Voz de personajes: propuesta, se ajusta en F4.

### F4 — Pipeline de traducción masiva

1. `tools/en/translate.py`: lotes por escena o pantalla, con glosario y contexto en el
   prompt. Salida en `data/en/out/`.
2. `tools/en/validate.py`: valida cada unidad con las reglas de `CLAUDE.md` (bytes, ancho,
   líneas, especificadores, control, glifos permitidos). Lo que falla vuelve al modelo con
   el motivo y el límite exacto, máximo N reintentos; lo que sigue fallando va a
   `data/en/review.jsonl`.
3. `tools/en/merge.py`: escribe los resultados en el maestro con `master_io`.
4. Orden de traducción:
   1. UI, menús, opciones
   2. Habilidades y logros
   3. RDB (jugadores, equipos, descripciones)
   4. My Life (`exe_ext`)
   5. Success / Pennant / resto de `exe`
5. Traducir `exe` de forma concisa: el tail pool de `exe_ext` sale de los bytes que
   sobran en esos slots.

**Cierre:** cada bloque compilado y probado en emulador antes de pasar al siguiente.

### F5 — Build completo y playtest

1. Build completo `--fresh` + verificadores.
2. Métricas: `trunc`, `스킵` de `exe_ext` (objetivo 0), tamaño del tail pool, kana residual.
3. Playtest: menús, una temporada de My Life hasta pasar el día 28, un escenario de
   Success completo.
4. Lista de defectos en `docs/EN_ISSUES.md`.

**Cierre:** las tres partidas de playtest sin crash ni texto cortado crítico.

### F6 — Hardware real (y release opcional)

1. Copiar a `atmosphere/contents/0100d1c01c194000/` en la Switch y repetir el playtest corto.
2. Opcional: xdelta de los 4 archivos (nunca datos del juego).

## 4. Riesgos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| El ASCII se renderiza a ancho completo | Texto ocupa el doble; casi nada cabe | **Confirmado y resuelto en F1**: el juego respeta la métrica de `UNCDFONT`; glifos ancho completo reempaquetados a ancho proporcional (`docs/EN_FONT.md`) |
| Tail pool insuficiente para `exe_ext` | Oraciones de My Life omitidas | Traducción concisa de `exe`; medir el pool tras cada bloque; acortar las omitidas |
| Pool de `exe_pool` no alcanza para el inglés | Strings largos cortados | Medir en F4; acortar los más largos |
| Diálogos ramificados fragmentados | Frases sin sentido en algunas escenas | Fuera de alcance; anotar escenas afectadas en F5 |
| **Frases armadas por fragmentos** (medido en F2) | 36,584 frases; sus fragmentos son el 31 % de los únicos del exe (55,744) y muchos se comparten entre frases. Solo ~5k (My Life) tienen frase completa redirigida | Diseñar antes de F4: traducir la frase completa y repartirla entre slots respetando fragmentos compartidos; evaluar ampliar la redirección a frase completa según espacio |
| La Switch tiene una versión distinta de v1.15.0 | Nada aplica | Verificar antes de F0; bloquear actualizaciones |
