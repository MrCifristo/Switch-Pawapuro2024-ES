# Guía de estilo — inglés

> F3 · 2026-10-17 · Glosario revisado por Milton (668 entradas). Decisiones suyas marcadas con ✅; la
> sección de voz de personajes sigue como propuesta y se ajusta con las primeras traducciones de F4.
> Glosarios: `glossary/abilities.tsv`, `glossary/terms.tsv`, `glossary/names.tsv`.

## Principios

1. **Fidelidad antes que localización.** Es una traducción de fans para jugar el original: se conserva
   el sabor japonés en vez de adaptarlo a un público occidental.
2. **Fuente = japonés (`jp`).** El coreano (`ko`) es solo contexto: upstream usó una misma traducción
   coreana para frases de distintos personajes con estilos diferentes.
3. **Inglés estadounidense**, ortografía americana (color, center, favorite).
4. **Concisión.** Cada texto tiene un límite de bytes y de ancho; ante la duda, la versión más corta
   que conserve el sentido. El validador manda (ver reglas técnicas en `CLAUDE.md`).

## Decisiones

| Tema | Regla |
|---|---|
| Honoríficos ✅ | Se conservan con guion: `Yabe-kun`, `Hayakawa-san`, `Ikari-senpai`, `Mizuki-chan`. `監督` en tratamiento directo → `Coach` (propuesta) |
| Protagonista ✅ | El nombre por defecto `パワプロ` del personaje del jugador (Success/My Life) → **Pijudo** (`Pijudo-kun`). Como marca o título (`パワプロ2024`, `パワプロショップ`) sigue siendo **Pawapuro**: decidir por contexto |
| Nombres ✅ | Originales romanizados (Hepburn). Modos: Success, My Life, Pennant, Eikan Nine, Pawafes. Marca: **Pawapuro**, nunca "Power Pros" |
| Orden de nombres | Ficticios: apellido + nombre, como en japonés (`Ikari Mamoru`). Jugadores reales: como aparezcan en el juego (normalmente solo el apellido) |
| Vocales largas | Sin macrón ni duplicar: `Tojo`, `Ryo`, `Kyoko`. Excepción establecida: `Shuuto` (lanzamiento) |
| Términos de béisbol | Terminología estadounidense estándar (`RBI`, `ERA`, `walk-off`, `pinch hitter`) salvo conceptos propios de Japón (`Koshien`, `Climax Series`) |
| Habilidades | Nombre de `abilities.tsv`. Columna `en_short` cuando el slot es estrecho |
| `○` `◎` `×` en nombres | `+`, `++`, `-` (`Pickoff +`, `Starter Aptitude ++`) |
| Comillas japonesas 「」『』 | `"…"` y `'…'` (el build las convierte a `^` y `{`) |
| `・・・` / `…` | `...` |
| `！！` / `？！` | `!!` / `?!` — conservar la intensidad, no multiplicar |
| Números de ancho completo | Dígitos normales (`１０００` → `1000`) |
| Onomatopeyas | Equivalente inglés si existe (`ドキドキ` → `*thump thump*`), si no, transliterar |

## Voz de los personajes

Mantener los tics verbales como rasgos consistentes en inglés, no borrarlos. Propuestas a confirmar:

| Personaje / tic | Propuesta |
|---|---|
| Yabe: `〜でやんす` | Terminar frases con `...yansu!` de forma ocasional y consistente |
| `〜ッス` (habla juvenil, kohai) | Registro informal y entusiasta (`Yessir!`, `Got it!`), sin tic fijo |
| `〜ですわ` / `〜ですの` (señorita) | Registro formal y algo altivo (`I daresay`, `quite`) |
| Kansai-ben (Abata, etc.) | Inglés coloquial marcado (`ain't`, `y'know`), sin caricatura |

## Frases por fragmentos

Hasta que la F4 defina la estrategia, cada fragmento se traduce **solo con su parte** (sin mover
contenido entre fragmentos), como hizo upstream. La traducción de la frase completa va en `exe_ext`
cuando existe.

## Lo que no se traduce

Registros basura del RDB (bytes binarios), IDs internos y textos sin japonés: los excluye
`tools/en/build_units.py`.
