# Fuente para texto latino — hallazgos de F1

> Probado en Eden v0.2.1 (OpenGL) el 2026-10-17. Herramientas: `tools/en/font_inventory.py`,
> `tools/en/build_font_pack.py`. Datos: `data/en/font_inventory.json`.

## Resumen

El juego **sí puede mostrar inglés proporcional sin tocar el ejecutable**: basta con modificar
los glifos de ancho completo (U+FF01–FF5E) en `COMMON_2D.CHK` y `COMMON_2D_2ND.CHK`.

Prueba 2c: barra del menú principal: `The quick brown fox jumps over the lazy dog.` cabe
completo antes de la etiqueta 【みんなで】対応 (con la fuente original solo cabían ~45 celdas).

## Lo que contiene la fuente original

| | COMMON_2D y COMMON_2D_2ND (FNTL 56 px y FNTS 44 px) |
|---|---|
| ASCII medio ancho `!`–`~` | **No existe** (solo el espacio, métrica 0) |
| Latinos con tilde `áéíóúñü¿¡` | **No existen** |
| Ancho completo U+FF01–FF5E | 92/94 — faltan `＂` (U+FF02) y `＇` (U+FF07) |
| `‘ ’ “ ” …` | Existen (ancho completo) |
| `– — • ·` | No existen |

## Cómo dibuja el juego el texto

1. **El ASCII se dibuja con los glifos de ancho completo.** Cambiar `Ａ–ｚ` en la fuente cambia el
   texto ASCII en pantalla (prueba 2: `ASCII: The fox` y `ＦＷ：Ｔｈｅ ｆｏｘ` se ven idénticos).
   → El texto inglés se guarda como ASCII (1 byte por carácter) y se ve con esos glifos.
2. **La métrica del glifo es el avance horizontal.** Registro UNCDFONT: `u32 unicode, u32 off,
   u32 met`; el avance es `met >> 8`. Original: 56 (FNTL) / 44 (FNTS) para todo.
3. **La métrica es también el ancho de fila del bitmap.** El bitmap 4bpp se lee en filas de
   `met >> 8` píxeles contiguas. Si se cambia la métrica sin reempaquetar las filas, las letras
   salen como rayas diagonales (prueba 2b).
4. **El bitmap está en `tag 'UNCDFONT' + off`** (= inicio del chunk + 0x10 + off), en las dos
   tablas. `ARCHITECTURE.md §5.2` dice −6 (FNTL) / 0 (FNTS): con eso los glifos se leen corridos y
   con la cola del glifo anterior. Upstream no lo notó porque copia slots completos entre fuentes.

## Receta actual (`build_font_pack.py --mode metric-test`)

Para cada glifo U+FF01–FF5E, en las dos fuentes y las dos tablas:

- columnas de tinta `[x_min, x_max]` del bitmap original;
- `x0 = x_min − 2` (par), `W = x_max − x0 + 1 + 2`, redondeado a par;
- se reescriben las filas como `h` filas contiguas de `W` px tomadas desde `x0`;
- métrica = `W << 8`.

El pack resultante (formato `PWRES2`) se deja en `$PAWA_ROOT/rdb_residual.pack` y lo aplica
`BUILD_RDB_FROM_MASTER.py` **sin** `--no-residual`. Contiene bitmaps del juego: no se commitea.

## Pendiente

- **Ajuste de espaciado (kerning):** `I:` y `W:` quedan algo justos; revisar márgenes por glifo.
- **Ancho del espacio:** el espacio ASCII tiene métrica 0 y aun así deja un hueco; medir cuánto.
- **Apóstrofe y comillas:** `'` y `"` no tienen glifo de ancho completo. Opción: dibujarlos sobre
  un glifo ASCII que el inglés no use (p. ej. `` ` `` o `^`) y que el encoder los sustituya → sigue
  costando 1 byte.
- **Tildes para español:** dibujarlas en celdas de kanji poco usados (3 bytes c/u), igual que el
  hangul de upstream, con el mismo formato proporcional.
- **Salto de línea automático:** comprobar si el juego corta por píxeles (métrica) o por número de
  caracteres. Define la regla de ancho del validador (`CLAUDE.md`: hoy "24 de ancho completo").
- **Otras pantallas:** confirmar que diálogos, menús y nombres usan las mismas dos fuentes.
