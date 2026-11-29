# Fase 2 (base) - .exe de Windows con PyInstaller en GitHub Actions Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Generate the Windows `.exe` of the gate app (`desktop/romeral.py`) automatically in GitHub Actions, as a `--onedir` PyInstaller build, without needing a Windows machine to compile it.

**Architecture:** A PyInstaller spec file (`desktop/romeral.spec`) defines the build (entry point, hidden imports). A GitHub Actions workflow (`.github/workflows/build-desktop-exe.yml`), triggered manually, runs that spec on a `windows-latest` runner with Python 3.12 and uploads the resulting `dist/ROMERAL/` folder as a workflow artifact. No GitHub Release is created; no signing is applied (both deferred, per `docs/PROYECTO.md`).

**Tech Stack:** PyInstaller, GitHub Actions (`windows-latest`, `actions/setup-python`, `actions/upload-artifact`), Python 3.12.

**Spec:** `docs/PROYECTO.md` (sección 6.1) plus the brainstorming conversation of this session. Agreed decisions:

- Packaging mode: `--onedir`, not `--onefile` — faster daily startup for the cashier (no self-extraction on every launch), at the cost of distributing a folder instead of a single file. The cashier still just double-clicks a desktop shortcut pointing at the `.exe` inside that folder, exactly like any normally-installed Windows program.
- Workflow trigger: manual (`workflow_dispatch`) only, for now — no automatic trigger on push, so nobody generates a build by accident during the season.
- Delivery: a GitHub Actions workflow artifact (downloadable from the Actions tab), not a GitHub Release.
- No code signing (`docs/PROYECTO.md` sección 6.1: Windows will show the unsigned-`.exe` warning; signing is optional and out of scope).
- Entry point: `desktop/romeral.py`. No bundled resource files are needed — confirmed by reading `boleta_termica_romeral.py`, `comprobantes_80mm.py`, `impresion_oficial.py` and `impresion_windows.py`: none of them loads a font, image or template file from disk relative to the script. Everything the app reads or writes at runtime lives under `~/Documents/ROMERAL_Datos`, outside the bundle.

## Global Constraints

- Python 3.12 (`CLAUDE.md`: "Desktop app: Python 3.12").
- Never commit credentials, `.env` files, SQLite databases, CAF files, or anything from `ROMERAL_Datos` (`CLAUDE.md`). The build must not embed any credential; `keyring` reads them from the OS keychain at runtime, never at build time.
- Changes to `desktop/` ship in small, separately tested releases; the previous version must stay installable (`CLAUDE.md`). This plan only adds build tooling — it does not modify any file `romeral.py` imports.
- No code signing; the unsigned-binary Windows warning is expected and accepted (`docs/PROYECTO.md` sección 6.1).

## Review Focus

- `keyring`'s backend discovery (`keyring.backends.Windows`) is resolved dynamically via `importlib.metadata` entry points everywhere it's used in this codebase (every `import keyring` in `desktop/*.py` is inside a function, never at module top level) — a known PyInstaller gotcha where the frozen build silently fails to find the Windows backend at runtime even though the build itself succeeds. Covered by Task 1's explicit `hiddenimports` for `keyring.backends.Windows` in the spec, and flagged as a residual risk in Task 1's notes: this can only be fully confirmed by someone actually running the built `.exe` on Windows and exercising a path that calls `keyring.get_password`/`set_password` (e.g. opening "Configuración" or attempting an emission) — the CI build job never calls into that code, it only imports it.
- A spec that silently drops a module PyInstaller's static analysis can't see (dynamic imports, lazy imports). Covered by Task 1's local build-and-launch smoke test, which exercises `romeral.py`'s own import graph the same way `pytest`'s `test_app_startup.py` does, catching anything PyInstaller's `Analysis` step missed for modules reachable from the top of `romeral.py`. Lazily-imported modules only used from deep inside specific flows (like `keyring`, see above) are not exercised by this smoke test and are covered by the explicit `hiddenimports` instead.
- The workflow accidentally running on every push instead of only on demand. Covered by Task 2's trigger check (`workflow_dispatch` only, verified by reading back the parsed YAML).
- The `dist/`/`build/` directories PyInstaller generates getting committed to git. Covered by Task 1's `.gitignore` entry and its own verification step.
- A build secret or the test `requirements-dev.txt` leaking into the production bundle. Covered by Task 2's workflow only installing `requirements_windows.txt` and `requirements-build.txt`, never `requirements-dev.txt`, and by Task 1 confirming the spec's `Analysis` uses no hardcoded path to anything under `ROMERAL_Datos`.

---

### Task 1: Write the PyInstaller spec and verify it locally

**Files:**
- Create: `desktop/romeral.spec`
- Create: `desktop/requirements-build.txt`
- Modify: `.gitignore` (repo root) — add `desktop/build/`, `desktop/dist/`, `*.spec.bak` (PyInstaller's own temp output; the spec file itself stays tracked)

**Interfaces:**
- Consumes: nothing (first task).
- Produces: `desktop/romeral.spec`, which Task 2's workflow invokes by exact path.

- [ ] **Step 1: Add `desktop/requirements-build.txt`**

```
# Build-only dependency for desktop/. Not needed to run or test the app.
pyinstaller>=6.10,<7
```

- [ ] **Step 2: Write `desktop/romeral.spec`**

A PyInstaller spec, `--onedir`, entry point `romeral.py`, app name `ROMERAL`, with:
- `hiddenimports=['keyring.backends.Windows', 'keyring.backends.macOS', 'keyring.backends.SecretService', 'keyring.backends.kwallet']` (keyring's backend discovery is dynamic everywhere it's called in this codebase; listing all stdlib-shipped backends keeps the spec correct on whichever OS actually runs the build — PyInstaller silently skips a hidden import that doesn't exist on the build platform, so this is safe to list even though only the Windows one matters for the real target).
- `datas=[]` (no resource files — confirmed in this plan's Architecture section).
- `console=False` (it's a Tkinter GUI app; no terminal window should appear).
- Exclude nothing explicitly; let PyInstaller's default analysis handle `tkinter`, `sqlite3`, `requests`, `zeep`, `PyMuPDF` (`fitz`), `Pillow`, `numpy`, `reportlab`.

- [ ] **Step 3: Add the PyInstaller build output directories to `.gitignore`**

Add to the repo-root `.gitignore`:
```
desktop/build/
desktop/dist/
```

- [ ] **Step 4: Build locally to verify the spec parses and the import graph resolves**

Run (from `desktop/`, inside the project's venv with `requirements_windows.txt` and `requirements-build.txt` installed):
```bash
pip install -r requirements-build.txt
pyinstaller romeral.spec --noconfirm
```
Expected: exits 0, with no `ModuleNotFoundError`/`ImportError` printed during the `Analysis` phase, and a `dist/ROMERAL/` directory is created (on macOS this produces a macOS-compatible `ROMERAL` binary inside that folder, not the Windows `.exe` — that only comes from Task 2's CI run — but a clean local build proves the spec itself and the static import graph are correct, which is the only part of this task a Mac can check).

- [ ] **Step 5: Smoke-test the locally built bundle**

Run: `timeout 5 ./dist/ROMERAL/ROMERAL` (the onedir build's own binary, not `python romeral.py`)
Expected: same as the existing `python romeral.py` smoke test used when this branch's Task 4 verified the source app — no `ModuleNotFoundError`/`FileNotFoundError` printed, process still running when the timeout kills it (proof the Tkinter main loop started and stayed up, not that it crashed immediately).

- [ ] **Step 6: Confirm the build output is not tracked by git**

Run: `git status --short desktop/build desktop/dist`
Expected: no output (both ignored).

- [ ] **Step 7: Commit**

```bash
git add desktop/romeral.spec desktop/requirements-build.txt .gitignore
git commit -m "build(desktop): add PyInstaller spec for the Windows .exe"
```

---

### Task 2: Write the GitHub Actions workflow

**Files:**
- Create: `.github/workflows/build-desktop-exe.yml`

**Interfaces:**
- Consumes: `desktop/romeral.spec` and `desktop/requirements-build.txt` from Task 1, by their exact paths.
- Produces: a workflow artifact containing `dist/ROMERAL/` (Windows build), for a person to download, unzip, and point a desktop shortcut at.

- [ ] **Step 1: Write `.github/workflows/build-desktop-exe.yml`**

```yaml
name: Build desktop .exe

on:
  workflow_dispatch:

jobs:
  build:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - name: Install dependencies
        working-directory: desktop
        run: |
          pip install -r requirements_windows.txt
          pip install -r requirements-build.txt
      - name: Build with PyInstaller
        working-directory: desktop
        run: pyinstaller romeral.spec --noconfirm
      - uses: actions/upload-artifact@v4
        with:
          name: ROMERAL-windows-${{ github.sha }}
          path: desktop/dist/ROMERAL
          if-no-files-found: error
```

- [ ] **Step 2: Verify the YAML parses and the trigger is exactly `workflow_dispatch`**

Run:
```bash
python3 -c "
import yaml
doc = yaml.safe_load(open('.github/workflows/build-desktop-exe.yml'))
assert list(doc[True if True in doc else 'on'].keys()) == ['workflow_dispatch'], doc
print('trigger OK:', doc[True if True in doc else 'on'])
"
```
(PyYAML parses the bare `on:` key as the boolean `True` under default settings — the assertion above accounts for that; if it raises `KeyError` instead, read the actual key printed by `list(doc.keys())` and adjust.)
Expected: prints `trigger OK: {'workflow_dispatch': None}`, no exception.

- [ ] **Step 3: Commit**

```bash
git add .github/workflows/build-desktop-exe.yml
git commit -m "ci: build the desktop .exe on demand with PyInstaller"
```

- [ ] **Step 4: Push the branch and trigger a real run**

```bash
git push -u origin <branch-name>
gh workflow run build-desktop-exe.yml --ref <branch-name>
gh run watch --exit-status
```
Expected: the run completes successfully on the `windows-latest` runner (this is the only environment that can prove the build actually works on Windows — Task 1's local build only proves the spec and import graph, not the real target OS).

- [ ] **Step 5: Confirm the artifact contains the expected binary**

```bash
gh run download --name ROMERAL-windows-$(git rev-parse HEAD) --dir /tmp/romeral-exe-check
ls /tmp/romeral-exe-check/ROMERAL.exe
```
Expected: `ROMERAL.exe` exists in the downloaded artifact. (This confirms the file is present — it cannot be executed or further verified from a non-Windows machine. The residual risk noted in this plan's Review Focus, about `keyring`'s Windows backend only being exercised at runtime, still requires someone to actually run this `.exe` on Windows before relying on it for emission.)

---

### Task 3: Document how to get the `.exe`

**Files:**
- Modify: `desktop/README.md`

**Interfaces:**
- Consumes: the workflow name and artifact naming from Task 2.

- [ ] **Step 1: Add a section to `desktop/README.md`, in Spanish, after "Instalación y ejecución en Windows"**

Cover:
- Que el `.exe` también se puede generar sin un PC Windows, desde GitHub Actions → pestaña Actions → workflow "Build desktop .exe" → Run workflow.
- Que el resultado es un artifact para descargar (una carpeta `ROMERAL`, no un solo archivo) y que hay que descomprimirla completa.
- Que para el uso diario del cajero, basta con crear un acceso directo en el escritorio apuntando a `ROMERAL.exe` dentro de esa carpeta — el cajero no interactúa con el resto de los archivos de la carpeta.
- Que Windows va a mostrar la advertencia de "editor desconocido" la primera vez, porque el `.exe` no está firmado (igual que ya documenta `docs/PROYECTO.md`), y que eso es esperado.

- [ ] **Step 2: Verify the section exists**

Run: `grep -ciE "Build desktop|acceso directo|editor desconocido" desktop/README.md`
Expected: 3 or more matches.

- [ ] **Step 3: Commit**

```bash
git add desktop/README.md
git commit -m "docs(desktop): explain how to get the Windows .exe from GitHub Actions"
```
