# Nombres del diccionario (`NAME_DIC.CHK`) — diseño (F4)

> 2026-10-17 · Propuesta.

## Qué es

30,115 registros, casi todos nombres en kanji (30,094), **ordenados por su lectura** en orden de
silabario (`安殿 阿出川 阿藤 阿刀田 跡部…` = Ado, Adegawa, Ato, Atoda, Atobe). Las lecturas no están
en el maestro. Probablemente es el diccionario de nombres para crear y generar jugadores, así que
estos nombres salen en muchas pantallas.

| Bytes disponibles (maxb) | Registros |
|---|---|
| 6 (= 5 letras) | 14,877 |
| 7–9 | 13,514 |
| ≥ 11 | ~1,700 |

Upstream también recortó (`阿出川` → `아데가`, "Adega"). En la evaluación los cuatro modelos
recortaron y adivinaron lecturas equivocadas: **no es trabajo para el LLM**.

## Plan

1. **Lecturas desde un diccionario de nombres**: JMnedict (EDRDG, CC BY-SA), que da lecturas de
   apellidos y nombres japoneses. Descargar una vez a `~/pawa/` (no al repo, por licencia y tamaño).
2. **Desambiguar con el orden del propio diccionario**: como `NAME_DIC` está ordenado por lectura,
   la lectura correcta de cada nombre tiene que quedar entre las de sus vecinos. Entre varias
   lecturas candidatas se elige la que respeta ese orden; los casos sin candidata válida se marcan.
3. **Romanizar** en Hepburn sin macrones (`Adegawa`, `Tojo`), mayúscula inicial.
4. **Espacio**:
   - Opción A (sin riesgo): recortar a `maxb - 1` con reglas fijas (quitar vocal final larga,
     `-gawa` → `-gw`…). Feo pero seguro.
   - Opción B (preferida): **reconstruir el STRING chunk** de `NAME_DIC.CHK` con cadenas más largas.
     ARCHITECTURE §4.2 documenta las reglas de reconstrucción (verificadas byte a byte en 43/43
     casos); el CHK crece y `BUILD_RDB_FROM_MASTER.py` ya sabe reubicarlo al final del RDB. Requiere
     una herramienta nueva (`tools/en/rebuild_string_chunk.py`) que primero reproduzca el original
     byte a byte y luego escriba nombres completos.
   - Comprobar en el emulador el ancho máximo con que la interfaz muestra un nombre (5 kanji ≈
     220 px en FNTS); un nombre romanizado de ~7–8 letras proporcionales cabe en ese ancho.
5. **Validar**: cada nombre ASCII, Hepburn, sin duplicar lecturas distintas para el mismo kanji.
