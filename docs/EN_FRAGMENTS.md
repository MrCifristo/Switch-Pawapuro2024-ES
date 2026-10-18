# Frases por fragmentos — diseño (F4)

> 2026-10-17 · Propuesta. Medido con `data/전체대사_재구성.json` + `data/마이라이프_대사.json` y la
> evaluación de modelos.

## El problema

El juego arma muchas frases uniendo fragmentos en orden (`[今日] [は] [待] [ちに] [待] [った]…`,
ARCHITECTURE §7). En inglés el orden de las palabras es otro, así que traducir pieza por pieza da
frases rotas.

| Medida | Valor |
|---|---|
| Frases multi-fragmento | 36,584 |
| Fragmentos distintos | 55,930 (31 % de los textos únicos del exe) |
| Fragmentos compartidos por > 1 frase | 18,753 (34 %) — `を` 1,552 frases, `に` 1,311, `今日` 787… |
| Frases con todos sus fragmentos exclusivos | 3,699 (10 %) |
| Bytes JP de esas frases completas | 2.63 MB → inglés estimado ~2.2 MB |
| Frases ya redirigidas por upstream (My Life, `exe_ext`) | 5,243 |

## La solución de upstream, y por qué en inglés llega más lejos

Upstream escribe la frase completa en el **tail pool** (restos libres de los slots tras la
inyección) y redirige la entrada RELA del primer fragmento a ella; los demás fragmentos de esa frase
apuntan a una cadena vacía (ARCHITECTURE §7.3, §8). Probado sin crashes (incluido el día 28 de My
Life). Los fragmentos compartidos no se tocan: solo cambian los punteros de esa frase.

El límite es el tamaño del pool: en coreano (3 bytes por carácter, como el japonés) apenas queda
holgura → 758 KB → solo My Life. **En inglés el texto ocupa ~0.76× los bytes del japonés** (medido
en la evaluación), así que cada slot del exe deja ~24 % libre. Sobre ~6 MB de texto del exe eso da
del orden de **1.5 MB extra** además de los ~0.76 MB actuales: suficiente para una gran parte de las
36,584 frases.

## Plan

1. **Coordenadas en 1.15.0.** Las escenas de `data/*.json` traen `ent_fpos` de la v1.8.0. Re-extraer
   las escenas del `main` 1.15.0 con las herramientas de upstream (`tools/EXTRACT_ALL_SCENES.py` y
   el filtro de `CANCEL_BAD_EXT.py`) para obtener las entradas RELA reales de cada frase.
2. **Traducir la frase completa**, no los fragmentos: van al bloque de diálogos con su escena como
   contexto (Haiku v2).
3. **Ampliar `exe_ext`** con esas frases en orden de prioridad (Success y eventos visibles primero).
   `BUILD_EXE.py` ya reparte en el pool y omite (`스킵`) lo que no cabe, dejando la versión por
   fragmentos: no hace falta tocar el builder.
4. **Fragmentos como respaldo**, para lo que no entre: traducir cada fragmento solo con su parte
   (regla actual del traductor), y para los compartidos una versión neutra que encaje en todas sus
   frases (contexto = varias frases donde aparece).
5. **Medir y ajustar:** tras cada build, `스킵` y tamaño del pool en el log de `BUILD_EXE.py`.

## Riesgos

- Upstream detectó frases "infladas" por la reconstrucción (UI o ramas pegadas). El filtro de
  `CANCEL_BAD_EXT.py` se aplica igual; revisar una muestra antes de ampliar.
- Diálogos con ramificación condicional siguen fuera de alcance (HISTORY §10).
- Cada redirección añade cambios en la tabla RELA: los `assert` y `VERIFY_EXE.py` siguen siendo la
  red de seguridad; probar My Life hasta el día 28 tras ampliar.
