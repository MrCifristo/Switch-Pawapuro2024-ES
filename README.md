# Jikkyou Powerful Pro Baseball 2024-2025 (Switch) — Fan translation EN / ES

Traducción de fans de 『実況パワフルプロ野球2024-2025』 para Nintendo Switch
(title ID `0100d1c01c194000`, actualización **v1.15.0**). Primero al **inglés**; cuando el
build en inglés funcione, se migra al **español**.

> **Estado:** F0 cerrada — el build coreano de upstream se reproduce byte a byte y corre en
> emulador. Siguiente: F1 (build identidad + inventario de fuente). Plan completo en
> [docs/EN_ROADMAP.md](docs/EN_ROADMAP.md).

**Este repositorio no contiene archivos del juego.** Cada quien necesita su propio dump.

## Origen

Este proyecto es un fork del parche coreano de la comunidad,
[snake7594/Switch-Pawapuro2024-KR](https://github.com/snake7594/Switch-Pawapuro2024-KR).
Todo el trabajo de ingeniería inversa es suyo: formato del ejecutable NSO, archivos RDB/RDI
cifrados, reconstrucción de fuentes y la técnica para mostrar diálogos fragmentados como
oraciones completas. Aquí no se rehace nada de eso; se cambia el idioma destino y se agrega
un pipeline de traducción con validación automática.

El README original (en coreano) está en [docs/README_KR.md](docs/README_KR.md).

## Requisitos

- Linux (probado en Fedora) con Python ≥ 3.10 y `numpy`
- Dump propio de la v1.15.0: `main` (ExeFS de la actualización) y `RES00.RDB`, `RES00.RDI`,
  `RES10.RDB` (RomFS `cdvdroot/`, con la actualización aplicada)
- ≥ 25 GB libres
- Emulador con carpeta de mods (probado en Eden) o Switch con Atmosphère

## Reproducir el build

```bash
python3 -m venv .venv && .venv/bin/pip install numpy

# Verifica MD5 de los 4 originales, arma el workspace y genera la base del ejecutable
.venv/bin/python tools/SETUP_WORKSPACE.py ~/pawa/ws --orig ~/pawa/dump --link

PAWA_ROOT=~/pawa/ws .venv/bin/python tools/BUILD_EXE.py              # → inject_out/main-built
PAWA_ROOT=~/pawa/ws .venv/bin/python tools/BUILD_RDB_FROM_MASTER.py --fresh   # → repack_out/
```

Verificación (desde el workspace):

```bash
cd ~/pawa/ws
<repo>/.venv/bin/python <repo>/tools/VERIFY_EXE.py main inject_out/main-built 번역_마스터.json '!exefs-작업/hangul_to_hanja.tsv'
<repo>/.venv/bin/python <repo>/tools/VERIFY_RDB.py repack_out 번역_마스터.json '!exefs-작업/hangul_to_hanja.tsv'
```

Con el maestro coreano sin cambios, `main-built` debe dar MD5
`feff0c268e9835d14c15a25e5409678f`. Si no coincide, algo está mal en el dump o en los datos.

Estructura del mod (Eden):

```
load/0100D1C01C194000/<mod>/exefs/main                 ← inject_out/main-built
load/0100D1C01C194000/<mod>/romfs/cdvdroot/RES00.RDB   ← repack_out/
load/0100D1C01C194000/<mod>/romfs/cdvdroot/RES00.RDI
load/0100D1C01C194000/<mod>/romfs/cdvdroot/RES10.RDB
```

## Cómo se organiza la traducción

- `data/번역_마스터.json` es la entrada del build. Su campo `ko` contiene el **texto destino
  del idioma activo** (se conserva el nombre para no tocar los builders de upstream).
- `data/ref/master_ko.json` es la copia inmutable del maestro coreano original.
- Las traducciones viven por idioma en `data/en/` (y más adelante `data/es/`); el maestro se
  regenera a partir de ellas.
- Herramientas nuevas en `tools/en/`; glosario en `glossary/`.
- El texto fuente para traducir es siempre el japonés (`jp`).

## Documentación

| Documento | Contenido |
|---|---|
| [docs/EN_ROADMAP.md](docs/EN_ROADMAP.md) | Plan por fases, alcance y riesgos |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Formatos y reglas de inyección (coreano) |
| [docs/HISTORY.md](docs/HISTORY.md) | Qué se intentó y por qué falló (coreano) |
| [docs/BUILD.md](docs/BUILD.md) | Build detallado de upstream (coreano) |
| [docs/PORTING.md](docs/PORTING.md) | Portar a nuevas versiones del juego (coreano) |

## Aviso

Proyecto personal sin fines de lucro, sin relación con KONAMI. 実況パワフルプロ野球 es marca
de KONAMI. No se distribuyen archivos del juego.
