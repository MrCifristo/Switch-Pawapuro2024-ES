# Pawapuro 2024-2025 (Switch) — English fan translation

> **Español:** traducción de fans al inglés de *Jikkyou Powerful Pro Baseball 2024-2025* para
> Switch. La versión en español vendrá después, sobre esta misma base. Las instrucciones de
> instalación de abajo valen igual; si tienes dudas, abre un *issue* en español.

Fan translation patch of 『実況パワフルプロ野球2024-2025』 (*eBASEBALL Powerful Pro Baseball
2024-2025*) for Nintendo Switch — title ID `0100d1c01c194000`, game update **v1.15.0**.

**This is an early alpha.** It boots and plays, but a large part of the game is still in
Japanese and the English text is machine-translated. It is released as-is so people can play
with it, report problems, fork it, or take it further. Spanish comes after English.

**No game files are included.** You need your own dump of the game (see below).

- [Status](#status)
- [Install (players)](#install-players)
- [Troubleshooting](#troubleshooting)
- [Build from source](#build-from-source)
- [How the translation works / contributing](#how-the-translation-works--contributing)
- [Credits](#credits) · [License and disclaimer](#license-and-disclaimer)

## Status

Version **v0.1.0-alpha**. Tested on the **Eden** emulator. Not yet tested on a real Switch.

| Part of the game | What it contains | In English |
|---|---|---|
| Executable text (`exe`) | Menus, help, Success / Pennant event text | ~68 % |
| Full-sentence pool (`exe_pool`) | Long lines that don't fit in place | ~67 % |
| Data files (`rdb`) | Menu buttons, teams, descriptions, **player names** | ~7 % |
| My Life full sentences (`exe_ext`) | My Life story sentences | 0 % |

Numbers come from `data/en/merge_report.json` (125,033 translated strings written).

What to expect:

- **Machine translation.** Text was translated with Claude (Haiku / Sonnet) using a fixed
  glossary (`glossary/`) and a style guide (`docs/EN_STYLE.md`), then checked automatically for
  length, line breaks and control codes. It has not been proofread by a human. Expect awkward
  or wrong lines.
- **Player names are still in Japanese.** They are handled in a separate block that isn't done.
- **My Life** story sentences are still in Japanese.
- **Text baked into images** (logos, some banners) is not translated.
- Some dialogues are built from fragments at runtime and may read oddly (inherited limitation
  from the Korean patch, see `docs/EN_FRAGMENTS.md`).
- Existing save files may keep showing old names. A new save is recommended.

## Install (players)

### 1 · What you need

1. **Your own copy of the game, updated to v1.15.0**, and these 4 files dumped from it:

   | File | Where it comes from | Original MD5 (v1.15.0) |
   |---|---|---|
   | `main` | ExeFS of the **v1.15.0 update** | `9164c7dc613bc2a447582ccee64c2256` |
   | `RES00.RDB` | RomFS `cdvdroot/` (update applied) | `46ccf287fd62e9e2d51b193e788555a0` |
   | `RES00.RDI` | RomFS `cdvdroot/` (update applied) | `3642336a108111be55a6851d3f2328db` |
   | `RES10.RDB` | RomFS `cdvdroot/` (update applied) | `f31f0418f0d6096d848fde10511c0878` |

   If any MD5 is different, your dump is from another version and the patch will not work.
2. About **16 GB of free space** (`RES00.RDB` is 6.6 GB and the original and patched copy
   exist at the same time).
3. Windows, Linux or macOS to apply the patch.

### 2 · Download

From the [latest release](../../releases/latest), download **all** of these:

```
pawapuro2024-en_main.xdelta
pawapuro2024-en_RES00.RDB.xdelta
pawapuro2024-en_RES00.RDI.xdelta
pawapuro2024-en_RES10.RDB.xdelta
pawapuro2024-en_tools.zip        ← apply_patch.bat, apply_patch.sh, xdelta3.exe
```

The release only contains *differences* against the original files, not game data.

### 3 · Apply the patch

Put **everything in one folder**: your 4 original files, the 4 `.xdelta` files and the
contents of `pawapuro2024-en_tools.zip`.

**Windows:** double-click `apply_patch.bat`.

**Linux / macOS:** install xdelta3 first (`sudo apt install xdelta3`, `sudo dnf install xdelta`
or `brew install xdelta`), then:

```bash
chmod +x apply_patch.sh
./apply_patch.sh
```

The script checks the MD5 of your 4 files, applies the patches (`RES00.RDB` takes a few
minutes) and creates this folder:

```
Pawapuro2024-EN/
    exefs/main
    romfs/cdvdroot/RES00.RDB
    romfs/cdvdroot/RES00.RDI
    romfs/cdvdroot/RES10.RDB
```

### 4 · Put it in your emulator or console

**Eden / yuzu-based emulators:** right-click the game → *Open Mod Data Location*, and copy the
whole `Pawapuro2024-EN` folder there:

```
load/0100D1C01C194000/Pawapuro2024-EN/exefs/...
load/0100D1C01C194000/Pawapuro2024-EN/romfs/...
```

**Ryujinx-based emulators:** right-click the game → *Open Mods Directory*, and copy the
`Pawapuro2024-EN` folder there:

```
mods/contents/0100d1c01c194000/Pawapuro2024-EN/exefs/...
mods/contents/0100d1c01c194000/Pawapuro2024-EN/romfs/...
```

**Switch with Atmosphère (untested):** copy the **contents** of `Pawapuro2024-EN` (the
`exefs` and `romfs` folders) to the SD card:

```
/atmosphere/contents/0100d1c01c194000/exefs/main
/atmosphere/contents/0100d1c01c194000/romfs/cdvdroot/...
```

The SD card must be **exFAT**: FAT32 can't hold `RES00.RDB` (6.6 GB).

Start the game. If the main menu shows English, it worked.

**Uninstall:** delete the `Pawapuro2024-EN` folder (or `atmosphere/contents/0100d1c01c194000`).
The game itself is never modified.

## Troubleshooting

| Problem | Cause / fix |
|---|---|
| `MD5 mismatch` for a file | Your dump is not v1.15.0, or `main` came from the base game instead of the update. Update the game to v1.15.0 and dump again. |
| Patching fails on `RES00.RDB` | Not enough disk space, or a corrupt download. Re-download that `.xdelta`. |
| Game is still fully in Japanese | Wrong mod folder. Use the emulator's *Open Mod Data Location / Open Mods Directory*. |
| Letters look broken or as boxes | Only some files were installed. All 4 files are required (the English font lives in `RES00.RDB`). |
| Some text is Japanese | Expected in this alpha. See [Status](#status). |

When reporting a problem, open an [issue](../../issues) with: emulator or console (and
version), the screen where it happens, and a screenshot.

## Build from source

Only needed if you want to change translations or the build. Players should use the release.

Requirements: Linux (tested on Fedora) or macOS, Python ≥ 3.10 with `numpy`, `xdelta3`, the 4
original files (above) and ≥ 25 GB free.

```bash
git clone https://github.com/MrCifristo/Switch-Pawapuro2024-ES.git
cd Switch-Pawapuro2024-ES
python3 -m venv .venv && .venv/bin/pip install numpy

# 1. Workspace: checks the MD5 of the 4 originals and prepares the build folder
.venv/bin/python tools/SETUP_WORKSPACE.py ~/pawa/ws --orig ~/pawa/dump --link
export PAWA_ROOT=~/pawa/ws

# 2. Translation units (large derived files, not committed)
.venv/bin/python tools/en/build_units.py

# 3. Proportional font pack for Latin text (derived from your game files, not committed)
.venv/bin/python tools/en/build_font_pack.py --mode latin

# 4. Write the English translations into the workspace master
.venv/bin/python tools/en/merge.py data/en/out/ui1/ data/en/out/exe1/ data/en/out/dlg1/

# 5. Build the executable and the data files
.venv/bin/python tools/BUILD_EXE.py                    # → $PAWA_ROOT/inject_out/main-built
.venv/bin/python tools/BUILD_RDB_FROM_MASTER.py --fresh  # → $PAWA_ROOT/repack_out/
```

Copy the results into a mod folder with the layout from [step 3](#3--apply-the-patch)
(`inject_out/main-built` → `exefs/main`, `repack_out/*` → `romfs/cdvdroot/`).

To produce release files (xdelta patches + tools zip + checksums):

```bash
tools/en/make_release.sh v0.1.0-alpha    # → dist/
```

More detail: `docs/BUILD.md` (upstream build, Korean), `docs/ARCHITECTURE.md` (file formats,
Korean), `docs/EN_ROADMAP.md` (plan, Spanish).

## How the translation works / contributing

- The source text is always the Japanese (`jp`). Korean is kept only as reference.
- `data/ref/master_ko.json` is the untouched Korean master from upstream.
- English results live in `data/en/out/<block>/*.keyed.jsonl` (`{"key", "en"}` per line).
  `tools/en/merge.py` writes them into the build master. Field `ko` in the master holds the
  **target text of the active language** (name kept so the upstream builders work unchanged).
- Every line is validated by `tools/en/validate.py`: byte budget, pixel width, line count,
  format specifiers, control codes and allowed glyphs. Lines that fail stay in Japanese.
- Glossary: `glossary/abilities.tsv` (special abilities), `glossary/terms.tsv`,
  `glossary/names.tsv`. Style: `docs/EN_STYLE.md`.
- Translation pipeline (Anthropic Batch API): `tools/en/make_batches.py` →
  `tools/en/translate_api.py` → `tools/en/collect.py`. See `docs/EN_TRANSLATOR.md`.

Internal design docs are in Spanish (English work) or Korean (upstream). Issues and pull
requests in English or Spanish are fine. Pull requests are welcome, especially:

- fixes to lines that read wrong (edit the `en` value in `data/en/out/...` and keep the key);
- player names (`docs/EN_NAMES.md`);
- My Life sentences and the remaining executable text;
- testing on real hardware.

| Document | Content |
|---|---|
| [docs/EN_ROADMAP.md](docs/EN_ROADMAP.md) | Phases, scope and risks (Spanish) |
| [docs/EN_FONT.md](docs/EN_FONT.md) | How Latin text is rendered with the game font (Spanish) |
| [docs/EN_STYLE.md](docs/EN_STYLE.md) | Translation style guide (Spanish) |
| [docs/EN_TRANSLATOR.md](docs/EN_TRANSLATOR.md) | Translator prompt and rules (Spanish) |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | File formats and injection rules (Korean) |
| [docs/HISTORY.md](docs/HISTORY.md) | What was tried and why it failed (Korean) |
| [docs/PORTING.md](docs/PORTING.md) | Porting to new game versions (Korean) |

## Credits

- **Reverse engineering, build tools and method:** the Korean fan translation
  [snake7594/Switch-Pawapuro2024-KR](https://github.com/snake7594/Switch-Pawapuro2024-KR)
  (NSO executable format, encrypted RDB/RDI archives, font rebuilding, and rebuilding
  fragmented dialogue into full sentences). This project only changes the target language and
  adds the English pipeline on top of it. Original README: [docs/README_KR.md](docs/README_KR.md).
- **English pipeline, font work and translation:** MrCifristo (Milton), with Claude (Anthropic).
- `xdelta3.exe` is [xdelta](https://github.com/jmacd/xdelta) (GPL).

## License and disclaimer

Same terms as the Korean upstream: translations, tools and documents may be freely used,
modified and redistributed **for non-commercial fan-translation purposes**. Forks and
continuations are welcome. See [LICENSE](LICENSE).

This is an unofficial fan project, not affiliated with or endorsed by KONAMI. 実況パワフルプロ野球
and Powerful Pro Baseball are trademarks of Konami Digital Entertainment. **No game data is
distributed**; you must own the game and dump your own files.
