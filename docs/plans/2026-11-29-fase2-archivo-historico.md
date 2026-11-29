# Fase 2 (base) - Archivo histórico de desktop/ Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Separate the ~82 historical files accumulated across versions of Rodrigo's app (release notes and one-off diagnostic launchers) from the live code in `desktop/`, renaming them to English, and replace the 64 `LEER_PRIMERO_*`/`LEEME*` files with a single `README.md` and a `CHANGELOG.md`, without touching any file that live code imports or executes.

**Architecture:** Pure file reorganization inside `desktop/`, no behavior change. Everything historical moves into `desktop/legacy/`, split into `release_notes/` (the old LEER/LEEME/txt review files) and `scripts/` (the one-off `.bat`/`.command` launchers that point at files no longer present in `desktop/`). All moves use `git mv` to keep history. No `.py` module is renamed or moved in this plan — that is deliberately deferred to a separate branch (see `docs/PROYECTO.md` sección 12, "reestructuración profunda").

**Tech Stack:** Shell (`git mv`, `grep`), Python/pytest for the existing regression suite in `desktop/tests/`.

**Spec:** `docs/PROYECTO.md` (secciones 6 y 12) plus the brainstorming conversation of this session. No separate design doc was written (the task is a bounded "small change"); the agreed decisions are:

- Scope: only historical files. Live code (`romeral.py` and every `.py` module it imports or runs via `subprocess`) is untouched in this plan.
- Historical files are renamed to English, normalized `snake_case`.
- Destination: `desktop/legacy/`, moved with `git mv`.
- New `README.md` and `CHANGELOG.md` in `desktop/`, in Spanish (per the project's documentation-language rule), reconstructed from the old `LEER_*` history.
- Verification: full `pytest` run plus a manual app-startup check, before asking for review.
- Flow: own branch, review by Nico, merge to `main`. The live-code restructuring is a separate future branch, not part of this plan.

## Global Constraints

- Code and identifiers: English. Documentation (`README.md`, `CHANGELOG.md`): Spanish. (`CLAUDE.md`)
- Never commit credentials, `.env` files, SQLite databases, CAF files, or anything from `ROMERAL_Datos`. (`CLAUDE.md`)
- Changes to `desktop/` ship in small, separately tested releases; the previous version must stay installable. (`CLAUDE.md`)
- All moves use `git mv`, never delete+recreate, so Git history on each file survives the move.
- No file that live code imports, subprocess-calls, or that is still an operative install/launch script may be moved or renamed in this plan.

## Review Focus

- A historical file is still referenced by live code or tests (e.g. a stray import or a path string) → moving it silently breaks the app at runtime instead of at review time. Covered by Task 1's reference-scan step.
- A file that *looks* like a one-off script by its name is actually wired into production — this already happened with `EMISION_REAL_CONTROLADA.py` (invoked by `romeral.py` via `subprocess`) and `Abrir_Emision_Controlada_Mac.command` (the manual launcher for that same live script). Covered by Task 1's explicit "must stay" list and its verification step.
- `git mv` is used incorrectly (e.g. `rm` + new file) and history is lost for a renamed file → covered by Task 1's `git log --follow` spot check.
- The new `README.md` omits one of the two platforms (Windows/Mac) the app actually runs on, leaving an operator without instructions → covered by Task 2's content checklist.
- The new `CHANGELOG.md` invents or drops a version that existed in the old `LEER_*` files → covered by Task 3's count-matching step (every version number found in the archived release notes must appear in the changelog).

---

## File inventory (decided during brainstorming)

**Stays in place, untouched (operative, or live code):**

All `.py` files in `desktop/` (26 files, including `EMISION_REAL_CONTROLADA.py`, `RESPUESTAS_SOAP_DTE.py`, `VALIDACION_DTE39.py` — all three are imported/subprocess-called by live code despite their names), plus:
`INSTALAR_WINDOWS.bat`, `CONFIGURAR_IMPRESORA_WINDOWS.bat`, `Abrir_en_Windows.bat`, `Abrir_en_Mac.command`, `ACTIVAR_VENTAS_AUTOMATICAS_Windows.bat`, `Abrir_Emision_Controlada_Mac.command`, `requirements-dev.txt`, `requirements_windows.txt`, `conftest.py`, `tests/`.

**Moves to `desktop/legacy/release_notes/`, renamed (70 files):** every `LEER_*`/`LEEME*.txt` file, plus `ACTUALIZACION_CONTROL_DTE.txt`, `CAMBIOS_2_8_0_REVISION.txt`, `CAMBIOS_Y_SEGURIDAD.txt`, `ESTADO_REAL_DE_LA_VERSION.txt`, `INTEGRACION_ETAPA_FINAL.txt`, `RESULTADO_REVISION_DTE39.txt`.

**Moves to `desktop/legacy/scripts/`, renamed (12 files):** the one-off `.bat`/`.command` launchers listed in Task 1's table — each one points at a `.py` script that is not present anywhere in `desktop/` (it only ever existed in the frozen `mock/ROMERAL_v2_10_19/` copy), confirming they stopped being functional the moment `desktop/` was seeded and are pure history.

---

### Task 1: Archive the historical files into `desktop/legacy/`

**Files:**
- Create: `desktop/legacy/release_notes/` (70 renamed files, via `git mv`)
- Create: `desktop/legacy/scripts/` (12 renamed files, via `git mv`)
- No file is edited — only moved and renamed. Content stays byte-identical.

**Interfaces:**
- Consumes: nothing (this is the first task).
- Produces: the final file layout that Task 2 (`README.md`) and Task 3 (`CHANGELOG.md`) must reference and read from.

- [ ] **Step 1: Move and rename the 70 release-notes files into `desktop/legacy/release_notes/`**

Run `git mv` once per file, old name → new name, exactly as follows (all paths relative to `desktop/`):

```
LEEME.txt                              -> legacy/release_notes/readme_legacy.txt
LEEME_INICIO.txt                       -> legacy/release_notes/getting_started_legacy.txt
LEER_ANTES_DE_PROBAR.txt               -> legacy/release_notes/read_before_testing.txt
LEER_ANTES_VERSION_CANDIDATA.txt       -> legacy/release_notes/read_before_candidate_version.txt
LEER_CORRECCION_SOAP.txt               -> legacy/release_notes/soap_fix_notes.txt
LEER_IMPRESION_FOLIO_26193.txt         -> legacy/release_notes/printing_notes_folio_26193.txt
LEER_INTEGRACION_v2_3.txt              -> legacy/release_notes/integration_notes_v2_3.txt
LEER_PRIMERO_EMISION_REAL.txt          -> legacy/release_notes/release_notes_real_emission.txt
LEER_PRIMERO_REDISENO.txt              -> legacy/release_notes/release_notes_redesign.txt
LEER_PRIMERO_WINDOWS_v2_9_1.txt        -> legacy/release_notes/release_notes_windows_v2_9_1.txt
LEER_PRIMERO_WINDOWS_v2_9_2.txt        -> legacy/release_notes/release_notes_windows_v2_9_2.txt
LEER_PRIMERO_v2_1.txt                  -> legacy/release_notes/release_notes_v2_1.txt
LEER_PRIMERO_v2_10_0.txt               -> legacy/release_notes/release_notes_v2_10_0.txt
LEER_PRIMERO_v2_10_1.txt               -> legacy/release_notes/release_notes_v2_10_1.txt
LEER_PRIMERO_v2_10_11.txt              -> legacy/release_notes/release_notes_v2_10_11.txt
LEER_PRIMERO_v2_10_13.txt              -> legacy/release_notes/release_notes_v2_10_13.txt
LEER_PRIMERO_v2_10_2.txt               -> legacy/release_notes/release_notes_v2_10_2.txt
LEER_PRIMERO_v2_10_3.txt               -> legacy/release_notes/release_notes_v2_10_3.txt
LEER_PRIMERO_v2_10_4_REVISION.txt      -> legacy/release_notes/release_notes_v2_10_4_review.txt
LEER_PRIMERO_v2_10_5.txt               -> legacy/release_notes/release_notes_v2_10_5.txt
LEER_PRIMERO_v2_10_7.txt               -> legacy/release_notes/release_notes_v2_10_7.txt
LEER_PRIMERO_v2_10_8.txt               -> legacy/release_notes/release_notes_v2_10_8.txt
LEER_PRIMERO_v2_10_9.txt               -> legacy/release_notes/release_notes_v2_10_9.txt
LEER_PRIMERO_v2_2.txt                  -> legacy/release_notes/release_notes_v2_2.txt
LEER_PRIMERO_v2_4.txt                  -> legacy/release_notes/release_notes_v2_4.txt
LEER_PRIMERO_v2_5.txt                  -> legacy/release_notes/release_notes_v2_5.txt
LEER_PRIMERO_v2_6.txt                  -> legacy/release_notes/release_notes_v2_6.txt
LEER_PRIMERO_v2_6_2.txt                -> legacy/release_notes/release_notes_v2_6_2.txt
LEER_PRIMERO_v2_6_3.txt                -> legacy/release_notes/release_notes_v2_6_3.txt
LEER_PRIMERO_v2_6_4.txt                -> legacy/release_notes/release_notes_v2_6_4.txt
LEER_PRIMERO_v2_6_5.txt                -> legacy/release_notes/release_notes_v2_6_5.txt
LEER_PRIMERO_v2_6_6.txt                -> legacy/release_notes/release_notes_v2_6_6.txt
LEER_PRIMERO_v2_6_7.txt                -> legacy/release_notes/release_notes_v2_6_7.txt
LEER_PRIMERO_v2_6_8.txt                -> legacy/release_notes/release_notes_v2_6_8.txt
LEER_PRIMERO_v2_6_9.txt                -> legacy/release_notes/release_notes_v2_6_9.txt
LEER_PRIMERO_v2_7_0.txt                -> legacy/release_notes/release_notes_v2_7_0.txt
LEER_PRIMERO_v2_7_1.txt                -> legacy/release_notes/release_notes_v2_7_1.txt
LEER_PRIMERO_v2_7_2.txt                -> legacy/release_notes/release_notes_v2_7_2.txt
LEER_PRIMERO_v2_7_3.txt                -> legacy/release_notes/release_notes_v2_7_3.txt
LEER_PRIMERO_v2_7_4.txt                -> legacy/release_notes/release_notes_v2_7_4.txt
LEER_PRIMERO_v2_7_5.txt                -> legacy/release_notes/release_notes_v2_7_5.txt
LEER_PRIMERO_v2_7_6.txt                -> legacy/release_notes/release_notes_v2_7_6.txt
LEER_PRIMERO_v2_7_7.txt                -> legacy/release_notes/release_notes_v2_7_7.txt
LEER_PRIMERO_v2_7_9.txt                -> legacy/release_notes/release_notes_v2_7_9.txt
LEER_PRIMERO_v2_8_0.txt                -> legacy/release_notes/release_notes_v2_8_0.txt
LEER_PRIMERO_v2_8_1.txt                -> legacy/release_notes/release_notes_v2_8_1.txt
LEER_PRIMERO_v2_9_0.txt                -> legacy/release_notes/release_notes_v2_9_0.txt
LEER_PRIMERO_v2_9_3.txt                -> legacy/release_notes/release_notes_v2_9_3.txt
LEER_PRIMERO_v2_9_4.txt                -> legacy/release_notes/release_notes_v2_9_4.txt
LEER_PRIMERO_v2_9_5.txt                -> legacy/release_notes/release_notes_v2_9_5.txt
LEER_PRIMERO_v2_9_6.txt                -> legacy/release_notes/release_notes_v2_9_6.txt
LEER_PRIMERO_v2_9_7.txt                -> legacy/release_notes/release_notes_v2_9_7.txt
LEER_PRIMERO_v2_9_8.txt                -> legacy/release_notes/release_notes_v2_9_8.txt
LEER_PRIMERO_v2_9_9.txt                -> legacy/release_notes/release_notes_v2_9_9.txt
LEER_v2_10_10_PRIMERA_EMISION.txt      -> legacy/release_notes/release_notes_v2_10_10_first_emission.txt
LEER_v2_10_14_AUTOMATIZACION.txt       -> legacy/release_notes/release_notes_v2_10_14_automation.txt
LEER_v2_10_15.txt                      -> legacy/release_notes/release_notes_v2_10_15.txt
LEER_v2_10_15_1_VERSION.txt            -> legacy/release_notes/release_notes_v2_10_15_1.txt
LEER_v2_10_16.txt                      -> legacy/release_notes/release_notes_v2_10_16.txt
LEER_v2_10_17_OPTIMIZACION.txt         -> legacy/release_notes/release_notes_v2_10_17_optimization.txt
LEER_v2_10_18_OPTIMIZACION.txt         -> legacy/release_notes/release_notes_v2_10_18_optimization.txt
LEER_v2_10_19.txt                      -> legacy/release_notes/release_notes_v2_10_19.txt
LEER_v2_10_6_AUTENTICACION.txt         -> legacy/release_notes/release_notes_v2_10_6_authentication.txt
LEER_v2_7_8.txt                        -> legacy/release_notes/release_notes_v2_7_8.txt
ACTUALIZACION_CONTROL_DTE.txt          -> legacy/release_notes/dte_control_update_notes.txt
CAMBIOS_2_8_0_REVISION.txt             -> legacy/release_notes/changes_v2_8_0_review.txt
CAMBIOS_Y_SEGURIDAD.txt                -> legacy/release_notes/changes_and_security_notes.txt
ESTADO_REAL_DE_LA_VERSION.txt          -> legacy/release_notes/actual_version_status.txt
INTEGRACION_ETAPA_FINAL.txt            -> legacy/release_notes/final_stage_integration_notes.txt
RESULTADO_REVISION_DTE39.txt           -> legacy/release_notes/dte39_review_result.txt
```

(`mkdir -p desktop/legacy/release_notes` first; `git mv` creates the destination file, so no separate `git add` is needed.)

- [ ] **Step 2: Move and rename the 12 one-off scripts into `desktop/legacy/scripts/`**

```
Verificar_Autenticacion_Produccion_SOLO_LECTURA.bat      -> legacy/scripts/check_production_auth_readonly.bat
Auditoria_PreEmision_SOLO_LECTURA.bat                    -> legacy/scripts/preemission_audit_readonly.bat
REVISAR_CONCILIACION_SIN_EMITIR_Windows.bat              -> legacy/scripts/review_reconciliation_no_emission_windows.bat
REPORTE_RENDIMIENTO_Windows.bat                          -> legacy/scripts/performance_report_windows.bat
REPORTE_ULTIMAS_10_VENTAS_Windows.bat                    -> legacy/scripts/last_10_sales_report_windows.bat
Abrir_Flujo_PLANO_v2_10_Windows.bat                      -> legacy/scripts/open_plain_flow_v2_10_windows.bat
Abrir_Flujo_PLANO_v2_10_1_Windows.bat                    -> legacy/scripts/open_plain_flow_v2_10_1_windows.bat
Abrir_Flujo_PLANO_v2_10_2_Windows.bat                    -> legacy/scripts/open_plain_flow_v2_10_2_windows.bat
Abrir_Prueba_DTE39_PLANO_Windows.bat                     -> legacy/scripts/open_plain_dte39_test_windows.bat
Abrir_Prueba_Impresion_80mm_v2_10_3_Windows.bat          -> legacy/scripts/open_plain_80mm_printing_test_v2_10_3_windows.bat
EMISION_UNICA_REAL_12000_Windows.bat                     -> legacy/scripts/single_real_emission_12000_windows.bat
IMPRIMIR_BOLETA_26193_80MM.bat                           -> legacy/scripts/print_receipt_folio_26193_80mm.bat
```

(`mkdir -p desktop/legacy/scripts` first.)

Do **not** move `Abrir_Emision_Controlada_Mac.command` — it launches the live `EMISION_REAL_CONTROLADA.py` and must stay at `desktop/`.

- [ ] **Step 3: Verify nothing in the live app or tests references a moved file by its old name**

Run (from `desktop/`):
```bash
grep -rniE "LEER_|LEEME|Abrir_Flujo_PLANO|Abrir_Prueba_|REVISAR_CONCILIACION_SIN_EMITIR|REPORTE_RENDIMIENTO|REPORTE_ULTIMAS_10_VENTAS|Auditoria_PreEmision|Verificar_Autenticacion_Produccion|EMISION_UNICA_REAL_12000|IMPRIMIR_BOLETA_26193|CAMBIOS_2_8_0|CAMBIOS_Y_SEGURIDAD|ESTADO_REAL_DE_LA_VERSION|INTEGRACION_ETAPA_FINAL|RESULTADO_REVISION_DTE39|ACTUALIZACION_CONTROL_DTE" --include='*.py' .
```
Expected: the `grep` over `*.py` returns no matches (no live module references any old filename). If it does, stop — that file must not be archived; remove it from the move list and re-run Step 1/2 for the rest.

- [ ] **Step 4: Confirm `git mv` preserved history on a sample of renamed files**

Run: `git log --follow --oneline -- desktop/legacy/release_notes/release_notes_v2_10_19.txt` and `git log --follow --oneline -- desktop/legacy/scripts/print_receipt_folio_26193_80mm.bat`
Expected: each prints the full prior commit history of the original file (not just one new commit).

- [ ] **Step 5: Run the existing test suite**

Run: `pytest desktop/ -v`
Expected: PASS, same results as before the move (no test references a moved file, since Step 3 already confirmed that for `.py` files, and tests only import `.py` modules).

- [ ] **Step 6: Commit**

`git mv` already stages each rename (as a delete+add pair Git detects as a rename). Confirm nothing else got staged, then commit:

```bash
git status  # confirm only the 82 expected renames show as staged, nothing else
git commit -m "chore(desktop): archive historical release notes and one-off scripts under legacy/"
```

---

### Task 2: Write `desktop/README.md`

**Files:**
- Create: `desktop/README.md`

**Interfaces:**
- Consumes: the final layout from Task 1 (`legacy/release_notes/`, `legacy/scripts/`, the operative scripts list).
- Produces: the single entry point a new reader (Rodrigo, or Nico months from now) uses to install, run and test the app. Task 3's `CHANGELOG.md` is linked from here.

- [ ] **Step 1: Write `desktop/README.md` in Spanish, covering:**

- Qué es la aplicación (una línea, igual a la descripción de `CLAUDE.md`).
- Instalación y ejecución en Windows: referenciar `INSTALAR_WINDOWS.bat`, `CONFIGURAR_IMPRESORA_WINDOWS.bat`, `Abrir_en_Windows.bat`, `ACTIVAR_VENTAS_AUTOMATICAS_Windows.bat`.
- Instalación y ejecución en Mac: referenciar `Abrir_en_Mac.command` y `Abrir_Emision_Controlada_Mac.command` (emisión manual de una venta puntual, explicar que no es el flujo normal de caja).
- Cómo correr las pruebas: `pytest desktop/ -v` (requiere `requirements-dev.txt`).
- Un puntero a `legacy/` explicando que ahí vive el historial de versiones anteriores (`legacy/release_notes/`) y lanzadores de diagnóstico ya no funcionales (`legacy/scripts/`), y que no se deben usar ni instalar.
- Un puntero a `CHANGELOG.md` para el historial de cambios version a versión.

- [ ] **Step 2: Verify required sections are present**

Run: `grep -ciE "windows|mac|pytest|legacy|changelog" desktop/README.md`
Expected: 5 or more matches (one per required topic above).

- [ ] **Step 3: Commit**

```bash
git add desktop/README.md
git commit -m "docs(desktop): add README replacing the LEER_PRIMERO chain"
```

---

### Task 3: Write `desktop/CHANGELOG.md`

**Files:**
- Create: `desktop/CHANGELOG.md`
- Read: every file now in `desktop/legacy/release_notes/` (source material)

**Interfaces:**
- Consumes: the moved-and-renamed files from Task 1.
- Produces: `desktop/CHANGELOG.md`, linked from `desktop/README.md` (Task 2).

- [ ] **Step 1: Extract every version number mentioned in `legacy/release_notes/` filenames and content**

Run: `grep -ohriE "v2[._][0-9]+([._][0-9]+)*" desktop/legacy/release_notes/*.txt | tr '[:upper:]' '[:lower:]' | sort -uV > /tmp/versions_found.txt`
Keep this file; Step 3 checks against it.

- [ ] **Step 2: Write `desktop/CHANGELOG.md` in Spanish, Keep-a-Changelog style, one entry per version found in Step 1**

Format per entry: `## [vX.Y.Z] - <qué cambió, en 1-3 líneas, resumido del archivo LEER correspondiente>`. Order newest first. Base each entry only on what its source file in `legacy/release_notes/` actually says — do not add anything the source does not support.

- [ ] **Step 3: Verify every version found in Step 1 appears in the changelog**

Run:
```bash
while read -r v; do grep -qi "$v" desktop/CHANGELOG.md || echo "MISSING: $v"; done < /tmp/versions_found.txt
```
Expected: no output (every version is present).

- [ ] **Step 4: Commit**

```bash
git add desktop/CHANGELOG.md
git commit -m "docs(desktop): add CHANGELOG reconstructed from the legacy release notes"
```

---

### Task 4: Final verification

**Files:** none created; verification only.

**Interfaces:**
- Consumes: the complete state from Tasks 1-3.

- [ ] **Step 1: Run the full test suite once more**

Run: `pytest desktop/ -v`
Expected: PASS, identical to Task 1 Step 5.

- [ ] **Step 2: Start the app once to confirm nothing broke at runtime**

Run (from `desktop/`): `python romeral.py` (or `py -3 romeral.py` if testing is done on Windows), then close it after confirming the main window opens without a traceback.
Expected: the Tkinter window opens; no `ModuleNotFoundError` or `FileNotFoundError` in the terminal.

- [ ] **Step 3: Confirm the working tree has no stray untracked or modified files outside the plan's scope**

Run: `git status`
Expected: clean, or only the commits from Tasks 1-3 on the current branch.

- [ ] **Step 4: Push the branch and open it for review**

```bash
git push -u origin <branch-name>
```
Then ask Nico to review before merging to `main`, per the project's workflow (`CLAUDE.md`, `docs/PROYECTO.md` sección 8). Do not merge without that review. The live-code restructuring (`.py` modules) starts as a new branch after this one is merged.
