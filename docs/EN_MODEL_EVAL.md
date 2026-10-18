# Evaluación de modelos — F4 (2026-10-17)

## Método

- **Muestra:** 300 textos estratificados (`tools/en/make_batches.py --sample eval`, semilla 7):
  tags 10, specs 30, multiline 30, mylife 40, ability 20, ui_rdb 60, label_exe 50, sentence 60.
- **Traducción:** un subagente de Claude Code por modelo, mismo prompt (`docs/EN_TRANSLATOR.md`),
  sin validar antes. Resultados en `data/en/out/eval/batch_00N.<modelo>.jsonl`.
- **Validador:** `tools/en/validate.py` (bytes, especificadores, etiquetas, ids, líneas, ancho).
- **Calidad:** juez ciego (Fable 5.1) sobre 150 textos (uno de cada dos), candidatos A–D barajados
  por texto; nota 1–5. Entrada/salida/mapeo en `data/en/eval/`. Sesgo posible: el juez es también
  candidato (no se observó: Fable quedó tercero en media).

## Resultados

| Modelo | Válidas 1.ª vez | Media | ≤ 2 | Notas 5 | Mejor | Tokens sesión | Tiempo |
|---|---|---|---|---|---|---|---|
| Haiku 5.5 | 276/300 (92 %) | 3.83 | 12 | 39 | 18.1 | 146 k | 4.3 min |
| Sonnet 5.5 | 282/300 (94 %) | 4.38 | 1 | 76 | 41.1 | 121 k | 4.0 min |
| Opus 5.5 | 282/300 (94 %) | 4.45 | 3 | 91 | 49.4 | 118 k | 4.8 min |
| Fable 5.1 | 279/300 (93 %) | 4.37 | 3 | 78 | 41.4 | 137 k | 10.3 min |

Por tipo (media): multiline H 4.06 / S 4.25 / O 4.75 / F 4.88 · mylife 3.46 / 4.46 / 4.54 / 4.69 ·
sentence 3.91 / 4.57 / 4.71 / 4.54 · ability 3.22 / 5.00 / 5.00 / 4.11 · label_exe 3.84 / 4.16 /
4.09 / 4.06 · ui_rdb 3.81 / 4.08 / 4.00 / 3.88 · specs 4.29 / 4.57 / 4.64 / 4.79 · tags (n=5) 3.40 /
4.60 / 4.60 / 4.60. Muestras por tipo pequeñas (5–35): diferencias < 0.2 son ruido.

Errores del validador: casi todos `width` (17–21 por modelo): textos multilínea donde el inglés no
cabe en el mismo espacio; son reales y van al bucle de reintento. Haiku además 6 `bytes` y 1 `lines`.

## Costo proyectado — 216,432 textos por API

Estimación por caracteres (±30 %), 2,164 peticiones de 100 textos, +7 % de reintentos, razonamiento
interno entre 1× y 3× la salida visible. ~19 M tokens de entrada, 5.5–11 M de salida.

| Modelo | Precio $/M (in/out) | Normal | Batch API (−50 %) |
|---|---|---|---|
| Haiku 5.5 | 0.10 / 0.50 | $5–7 | $2–4 |
| Sonnet 5.5 | 2 / 10 | $93–149 | $47–74 |
| Opus 5.5 | 4 / 20 | $187–298 | $93–149 |
| Fable 5.1 | 10 / 50 | $466–744 | $233–372 |
| deepseek-flash | 0.15 / 0.60 (fuera de punta) | $6–10 | — |
| deepseek-v4-pro | 0.66 / 1.98 (fuera de punta) | $23–35 | — |

DeepSeek: precios de la página oficial (sin fecha de vigencia); calidad no evaluada todavía.

## Hallazgos para el pipeline

- **Nombres de `NAME_DIC.CHK`:** slots de 6 bytes (5 letras) para nombres de 2 kanji; los cuatro
  modelos recortan romanizaciones y el juez detectó lecturas equivocadas inferidas del orden del
  diccionario. Necesitan una estrategia propia (fuente de lecturas + posible ampliación del slot
  reconstruyendo el STRING chunk, ARCHITECTURE §4.2), no traducción por LLM.
- **Textos multilínea:** el inglés no cabe en el mismo número de líneas en ~6 % de los casos;
  el reintento debe pedir resumir con el límite en px.

## Ronda 2 — prompt v2, formato compacto y revisión (2026-10-17)

Cambios: guía v2 (`EN_TRANSLATOR.md` → "Common mistakes to avoid", sacada de los errores de Haiku),
formato compacto (`tools/en/compact.py`, −39 % de entrada), revisor (`docs/EN_REVIEWER.md`) que
solo devuelve lo que cambia. Mismo juez ciego (Fable 5.1), mismos 150 textos, 6 candidatos.
Sonnet y Opus son los de la ronda 1 (prompt v1, formato completo) como referencia.

| Variante | Válidas | Media | ≤ 2 | Notas 5 | Diálogo | Interfaz | Técnico | Tokens sesión |
|---|---|---|---|---|---|---|---|---|
| Sonnet 5.5 (r1) | 94 % | 4.45 | 1 | 82 | 4.44 | 4.46 | 4.42 | 121 k |
| Opus 5.5 (r1) | 94 % | **4.52** | 3 | 91 | **4.67** | 4.40 | 4.42 | 118 k |
| Haiku 5.5 v2 | 94 % | 4.30 | 4 | 69 | 4.42 | 4.24 | 4.11 | 136 k |
| Haiku v2 + revisión selectiva Sonnet | 94 % | 4.31 | 4 | 70 | 4.45 | 4.24 | 4.11 | +71 k |
| Haiku v2 + revisión completa Sonnet | 94 % | 4.32 | 4 | 71 | 4.44 | 4.27 | 4.11 | +83 k |
| Sonnet 5.5 esfuerzo bajo (compacto, v2) | 94 % | 4.31 | 1 | 67 | 4.20 | 4.40 | 4.32 | 92 k |

Diálogo = sentence + mylife + multiline · Interfaz = label_exe + ui_rdb + ability · Técnico = specs + tags.

Conclusiones:
- **La guía v2 sube mucho a Haiku**: 3.83 → 4.30, y en diálogo iguala a Sonnet (4.42 vs 4.44).
- **La revisión no aporta**: los revisores cambiaron 9/300 y 6/170 textos, no corrigieron ninguno
  de los 19 rechazos del validador, y la media apenas se mueve (+0.01–0.02). Descartada como paso
  general; las violaciones de reglas las atrapa el validador y vuelven al traductor con el límite.
- **Esfuerzo bajo perjudica a Sonnet en diálogo** (4.44 → 4.20) aunque ahorra ~24 % de tokens.
- Opus sigue siendo el mejor en diálogo (4.67).

## Piloto por API (Batch) — `tools/en/translate_api.py` (2026-10-18)

Mismos 300 textos (formato compacto, prompt v2 + nota de salida JSON por structured outputs).
Válidas según `validate.py`, frente a los subagentes de Claude Code:

| Variante | Válidas | Fallos de bytes | Salida (tokens) | Costo 300 textos |
|---|---|---|---|---|
| Sonnet high, prompt v2 | 245 | 39 | 7.7 k | $0.07 |
| Sonnet high + "cuenta los caracteres" | 255 | 27 | 16 k | $0.11 |
| **Sonnet xhigh** + "cuenta" | **281** | 1 | 64 k | $0.34 |
| Haiku medium, prompt v2 | 255 | 25 | 36 k | $0.01 |
| **Haiku medium** + "cuenta" | **277** | 2 | 42 k | $0.01 |
| Subagentes (referencia) | Sonnet 282 · Haiku 276 | 0 · 6 | — | — |

- Por API Sonnet en `high` casi no razona (la salida es solo el JSON) e ignora `max`; la instrucción
  de contar antes de responder (en `API_NOTE`) ayuda, y `xhigh` lo deja al nivel de los subagentes.
- Proyección por texto: Haiku ≈ $0.00004 · Sonnet high ≈ $0.0004 · Sonnet xhigh ≈ $0.0011.

## Bloques exe1 + dlg1 por API (2026-10-18)

124,291 textos (exe1: 111,118 interfaz y descripciones del exe; dlg1: 13,173 conversaciones).
Sonnet `high` para interfaz, Haiku `medium` para frases; reintentos de Sonnet en `xhigh`.

| Pasada | Textos | Válidos acumulados | Costo |
|---|---|---|---|
| Primera | 124,291 | 117,463 (94.5 %) | $17.21 |
| Reintento 1 (lotes de 100) | 6,828 | 120,192 | $5.60 |
| Reintento 2 (lotes de 25) | 4,099 | 124,217 | $3.54 |
| Reintento 3 (tras el fix de `%`) | 91 | 124,281 (99.99 %) | $0.09 |
| **Total** | | | **$26.44** |

- Reintentos en `xhigh` con lotes de 100: 20 de 34 peticiones se cortaron por `max_tokens` (32k).
  Ahora `MAX_TOKENS = 64000` y `collect.py --size 25` para los reintentos.
- **`%` suelto** (`50% Album` → `% A`, `Win %`): `VERIFY_EXE` lo detectó como especificador de más.
  `validate.enc(en, jp)` escribe todo `%` que no sea un especificador del original como `％`
  (mismo glifo, 3 bytes); el validador cuenta esos bytes y el regex incluye `%a`/`%A`.
- Build: `VERIFY_EXE` y `VERIFY_RDB` pasan. Mod `F4-EXE1` (incluye ui1). Pendiente de prueba en Eden.
