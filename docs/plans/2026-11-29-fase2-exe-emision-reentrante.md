# Fase 2 (base) - Emisión re-entrante dentro del .exe empaquetado Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make DTE 39 emission work inside the PyInstaller `.exe` built in PR #3, by making `ROMERAL.exe` re-launch itself (instead of a nonexistent `EMISION_REAL_CONTROLADA.py` file) when running frozen, without changing behavior at all for the existing source install.

**Architecture:** `EMISION_REAL_CONTROLADA.py` already exposes its work as a plain function, `operacion(venta_id, confirmacion)` — it is not only a script. `romeral.py` gets a new helper, `_comando_emision(venta_id, total)`, that builds the subprocess argv differently depending on `getattr(sys, 'frozen', False)`: unchanged (current behavior, call the script by path) when not frozen; `[sys.executable, '--emitir-venta', str(venta_id), f'EMITIR {venta_id} {total}']` when frozen, which re-invokes `ROMERAL.exe` itself. A new block at the top of `romeral.py`'s `if __name__=='__main__':` section recognizes that argv shape, calls `EMISION_REAL_CONTROLADA.operacion` directly, prints the result, and exits — before anything related to the main window is built.

**Tech Stack:** Python 3.12, `subprocess`, `sys.frozen` (set by PyInstaller's bootloader at runtime, absent otherwise), `pytest` with `runpy` (existing pattern from `desktop/tests/test_app_startup.py`), GitHub Actions `windows-latest` for the one check that can't be done on macOS.

**Spec:** `docs/PROYECTO.md` (secciones 3-5, boleta de entrada online y emisión; sección 6.1) and the brainstorming conversation of this session. Agreed decisions:

- Fix it by making the `.exe` re-launch itself with a flag, not by bundling a Python interpreter or inlining emission into the main process (loses the subprocess isolation and the hard 100-second timeout that already exist and are load-bearing: `conn.execute(...)` DB writes happen before the network call specifically so a hung SOAP call can be killed from outside without corrupting state).
- Zero behavior change for the existing source install (`python romeral.py` / `INSTALAR_WINDOWS.bat`) — the non-frozen branch of `_comando_emision` must produce the exact argv that exists today.
- Tests must never call `EMISION_REAL_CONTROLADA.operacion` for real — every test fakes it. (`CLAUDE.md`: "Never issue real boletas or call Facturacion.cl `Procesar` in production from tests or scripts.")
- The one thing that cannot be verified from macOS — whether Windows actually delivers the re-launched, `console=False` exe's stdout/stderr through the pipes `subprocess.run(capture_output=True)` sets up — gets a real `windows-latest` run before this is considered done. Since `workflow_dispatch` can't be triggered from an unmerged branch (already hit this limitation in PR #3), Task 2 temporarily adds a `push` trigger to get that one real signal, then removes it before the final commit — the shipped workflow stays `workflow_dispatch`-only, per the standing decision in PR #3.

## Global Constraints

- Never issue real boletas or call Facturacion.cl `Procesar` from tests or scripts; real issuance needs Nico's explicit approval each time (`CLAUDE.md`). Every test in this plan fakes `EMISION_REAL_CONTROLADA.operacion` — none of them can reach a real network call, because none of them passes real production config for `validacion_produccion.CONFIG` to exist.
- Code and identifiers: English; UI: Spanish only (`CLAUDE.md`). No UI text changes in this plan.
- Test first for business logic (`CLAUDE.md`). This plan changes how emission is dispatched, which is business-logic-adjacent — every behavior change here gets a failing test first.
- Changes to `desktop/` ship in small, separately tested releases; the previous version must stay installable (`CLAUDE.md`). The non-frozen path must be provably unchanged (Task 1's regression test).

## Review Focus

- The non-frozen (source install) path's argv changes by accident, breaking the installation the gate PC actually uses today. Covered by Task 1's regression test, which pins the exact current argv.
- `romeral.py`'s re-entrant check runs after some other module-level side effect that assumes a full GUI session (window creation, `messagebox`, etc.) has already started, causing the frozen emission path to crash or hang instead of running the function and exiting. Covered by Task 1's subprocess test, which runs the real file via `runpy.run_path(..., run_name='__main__')` exactly like `test_app_startup.py` already does, and asserts the process exits without ever reaching `Tk.mainloop`.
- `operacion()` raising an exception (the normal "stop, don't retry" outcome documented in `EMISION_REAL_CONTROLADA.py`'s own docstring) is swallowed or misreported by the new dispatch path, instead of reaching `romeral.py`'s existing `except Exception as exc: mensaje=f'RESULTADO INCIERTO...'` handling the same way a real subprocess failure would. Covered by Task 1's second subprocess test (faked `operacion` that raises).
- The frozen re-launch argv is malformed in a way that only shows up with real argv parsing on Windows (quoting, path separators) — can't be fully ruled out from macOS. Covered by Task 2's real `windows-latest` run, with the residual risk (stdout/stderr delivery through `console=False`) explicitly disclosed either way in the PR.
- This change touches two call sites (`romeral.py:791` and `romeral.py:957`, the automatic and manual emission flows) — if only one is updated to use `_comando_emision`, the other keeps calling a path that doesn't exist when frozen, and the bug stays half-fixed. Covered by Task 1's step that updates both and a grep check that no literal `EMISION_REAL_CONTROLADA.py` path-join remains inline.

---

### Task 1: Make `romeral.py` dispatch emission correctly when frozen

**Files:**
- Modify: `desktop/romeral.py` (add `_comando_emision`, update both subprocess call sites at the current lines 791 and 957, add the re-entrant dispatch block before `if __name__=='__main__':`'s existing body)
- Test: `desktop/tests/test_app_startup.py`

**Interfaces:**
- Produces: `_comando_emision(venta_id: int, total: int) -> list[str]`, a module-level function in `romeral.py`, used by both existing emission call sites.

- [ ] **Step 1: Write the failing regression test for the non-frozen argv (current behavior, pinned)**

Add to `desktop/tests/test_app_startup.py`:

```python
RUN_COMANDO_EMISION = """
import runpy
import sys
mod = runpy.run_path('romeral.py', run_name='_probe')
print(mod['_comando_emision'](5, 12000))
"""

RUN_COMANDO_EMISION_FROZEN = """
import runpy
import sys
sys.frozen = True
mod = runpy.run_path('romeral.py', run_name='_probe')
print(mod['_comando_emision'](5, 12000))
"""


def test_comando_emision_targets_the_script_by_path_when_not_frozen(tmp_path):
    result = _run(RUN_COMANDO_EMISION, tmp_path)
    assert result.returncode == 0, result.stderr
    assert "EMISION_REAL_CONTROLADA.py', '--venta', '5', 'EMITIR 5 12000'" in result.stdout


def test_comando_emision_relaunches_itself_when_frozen(tmp_path):
    result = _run(RUN_COMANDO_EMISION_FROZEN, tmp_path)
    assert result.returncode == 0, result.stderr
    assert "'--emitir-venta', '5', 'EMITIR 5 12000'" in result.stdout
    assert 'EMISION_REAL_CONTROLADA.py' not in result.stdout
```

(`run_name='_probe'` runs every module-level statement in `romeral.py` — including the `_comando_emision` definition — without executing the `if __name__=='__main__':` block, so no window is built and nothing needs to be stubbed. This is the same `_run`/subprocess-with-clean-HOME harness the file already uses, reused as-is.)

- [ ] **Step 2: Run the two new tests to verify they fail for the right reason**

Run: `pytest desktop/tests/test_app_startup.py -k comando_emision -v`
Expected: both FAIL with `KeyError: '_comando_emision'` (the function doesn't exist yet), not an import error or a syntax error.

- [ ] **Step 3: Add `_comando_emision` to `desktop/romeral.py`**

Add right after the `DB = APP_DIR / 'romeral.sqlite3'` line (before the `conn = sqlite3.connect(DB)` block):

```python
def _comando_emision(venta_id, total):
    confirmacion = f'EMITIR {venta_id} {total}'
    if getattr(sys, 'frozen', False):
        return [sys.executable, '--emitir-venta', str(venta_id), confirmacion]
    return [sys.executable, str(Path(__file__).with_name('EMISION_REAL_CONTROLADA.py')),
            '--venta', str(venta_id), confirmacion]
```

- [ ] **Step 4: Run the two new tests to verify they pass**

Run: `pytest desktop/tests/test_app_startup.py -k comando_emision -v`
Expected: both PASS.

- [ ] **Step 5: Update both existing subprocess call sites to use `_comando_emision`**

At the current line 791 (inside the automatic-emission `trabajo()` closure) and line 957 (inside the manual "EMITIR BOLETA REAL" `trabajo()` closure), replace the inline argv construction:

```python
proceso=subprocess.run([sys.executable,str(Path(__file__).with_name('EMISION_REAL_CONTROLADA.py')),
  '--venta',str(venta_id),f'EMITIR {venta_id} {total}'],capture_output=True,text=True,
  timeout=100,cwd=str(Path(__file__).parent))
```
and
```python
proceso=subprocess.run([sys.executable,str(Path(__file__).with_name('EMISION_REAL_CONTROLADA.py')),'--venta',str(vid),f'EMITIR {vid} {total}'],capture_output=True,text=True,timeout=100,cwd=str(Path(__file__).parent))
```

with (adjusting the local variable name — `venta_id` at line 791, `vid` at line 957):

```python
proceso=subprocess.run(_comando_emision(venta_id, total),capture_output=True,text=True,timeout=100,cwd=str(Path(__file__).parent))
```

- [ ] **Step 6: Verify no inline `EMISION_REAL_CONTROLADA.py` path construction remains at the call sites**

Run: `grep -n "with_name('EMISION_REAL_CONTROLADA.py')" desktop/romeral.py`
Expected: exactly one match — inside `_comando_emision` itself, not at either of the two former call-site locations.

- [ ] **Step 7: Write the failing test for successful re-entrant dispatch**

Add to `desktop/tests/test_app_startup.py`:

```python
RUN_EMITIR_VENTA_SUCCESS = """
import runpy
import sys
import tkinter
import EMISION_REAL_CONTROLADA
tkinter.Tk.mainloop = lambda self: print('STARTUP_OK')
EMISION_REAL_CONTROLADA.operacion = lambda vid, conf: f'FAKE RESULT {vid} {conf}'
sys.argv = ['romeral.py', '--emitir-venta', '5', 'EMITIR 5 12000']
runpy.run_path('romeral.py', run_name='__main__')
"""


def test_running_romeral_with_emitir_venta_flag_dispatches_without_opening_a_window(tmp_path):
    result = _run(RUN_EMITIR_VENTA_SUCCESS, tmp_path)
    assert result.returncode == 0, result.stderr
    assert 'FAKE RESULT 5 EMITIR 5 12000' in result.stdout
    assert 'STARTUP_OK' not in result.stdout
```

(`Tk.mainloop` is stubbed here, same as `RUN_AS_MAIN`, purely so the RED run below fails fast on a wrong-output assertion instead of opening a real window and hanging until `_run`'s 120-second subprocess timeout.)

- [ ] **Step 8: Run it to verify it fails for the right reason**

Run: `pytest desktop/tests/test_app_startup.py -k emitir_venta_flag -v`
Expected: FAIL — the process falls through to the stubbed `Romeral().mainloop()` because the dispatch block doesn't exist yet, so stdout has `STARTUP_OK` instead of `FAKE RESULT 5 EMITIR 5 12000`; the first assertion fails immediately (no hang).

- [ ] **Step 9: Write the failing test for the error path**

Add to `desktop/tests/test_app_startup.py`:

```python
RUN_EMITIR_VENTA_FAILURE = """
import runpy
import sys
import tkinter
import EMISION_REAL_CONTROLADA
tkinter.Tk.mainloop = lambda self: print('STARTUP_OK')
def _boom(vid, conf):
    raise RuntimeError('RESULTADO INCIERTO. NO REPETIR. Revisar portal Facturacion.com antes de cualquier acción.')
EMISION_REAL_CONTROLADA.operacion = _boom
sys.argv = ['romeral.py', '--emitir-venta', '5', 'EMITIR 5 12000']
runpy.run_path('romeral.py', run_name='__main__')
"""


def test_running_romeral_with_emitir_venta_flag_reports_operacion_failure_on_stderr(tmp_path):
    result = _run(RUN_EMITIR_VENTA_FAILURE, tmp_path)
    assert result.returncode == 2
    assert 'EMISIÓN DETENIDA: RESULTADO INCIERTO' in result.stderr
    assert 'STARTUP_OK' not in result.stdout
```

- [ ] **Step 10: Run it to verify it fails for the right reason**

Run: `pytest desktop/tests/test_app_startup.py -k emitir_venta_flag -v`
Expected: both new tests from Steps 7 and 9 FAIL (success case: no dispatch code yet; failure case: same reason).

- [ ] **Step 11: Add the re-entrant dispatch block to `desktop/romeral.py`**

Replace:
```python
if __name__=='__main__':
 try:Romeral().mainloop()
 finally:conn.close()
```
with:
```python
if __name__=='__main__':
 if len(sys.argv)==4 and sys.argv[1]=='--emitir-venta':
  import EMISION_REAL_CONTROLADA
  try:
   print(EMISION_REAL_CONTROLADA.operacion(int(sys.argv[2]),sys.argv[3]),flush=True)
  except Exception as exc:
   print('EMISIÓN DETENIDA: '+str(exc),flush=True,file=sys.stderr)
   conn.close()
   sys.exit(2)
  conn.close()
  sys.exit(0)
 try:Romeral().mainloop()
 finally:conn.close()
```

(Mirrors `EMISION_REAL_CONTROLADA.py`'s own `if __name__=='__main__':` argv contract exactly — same argument count check, same exit code on failure — so the message `romeral.py`'s calling code receives via `proceso.stdout`/`proceso.stderr` is identical whether emission ran as an external script or as this re-entrant call.)

- [ ] **Step 12: Run the Step 7 and Step 9 tests to verify they pass**

Run: `pytest desktop/tests/test_app_startup.py -k emitir_venta_flag -v`
Expected: both PASS.

- [ ] **Step 13: Run the full existing suite to confirm nothing else broke**

Run: `pytest desktop/ -v`
Expected: PASS, same count as before plus the 4 new tests (36 total).

- [ ] **Step 14: Commit**

```bash
git add desktop/romeral.py desktop/tests/test_app_startup.py
git commit -m "fix(desktop): make DTE emission work inside the frozen .exe

Make the .exe re-launch itself with --emitir-venta instead of shelling
out to EMISION_REAL_CONTROLADA.py, which doesn't exist inside a
PyInstaller bundle and can't be run by sys.executable there (it isn't a
Python interpreter once frozen). The source install's behavior is
unchanged — the frozen-only branch is the only new code path."
```

---

### Task 2: Get one real Windows signal before calling this done

**Files:**
- Temporarily modify, then revert: `.github/workflows/build-desktop-exe.yml`
- Modify: `desktop/README.md` (remove the "cannot emit boletas" warning from PR #3, once this is verified; replace with the residual-risk note below)

**Interfaces:**
- Consumes: Task 1's fix.

- [ ] **Step 1: Temporarily add a `push` trigger to the workflow**

In `.github/workflows/build-desktop-exe.yml`, change:
```yaml
on:
  workflow_dispatch:
```
to:
```yaml
on:
  push:
    branches: [fase2-exe-pyinstaller]
  workflow_dispatch:
```

- [ ] **Step 2: Commit, push, and watch the run**

```bash
git add .github/workflows/build-desktop-exe.yml
git commit -m "test: temporarily trigger the exe build on push to verify the frozen re-launch on real Windows"
git push
gh run watch --exit-status
```
Expected: the `windows-latest` run completes successfully.

- [ ] **Step 3: Confirm the build artifact exists**

```bash
gh run list --branch fase2-exe-pyinstaller --limit 1
gh run download --dir /tmp/romeral-exe-check-2 <run-id>
ls /tmp/romeral-exe-check-2/ROMERAL.exe
```
Expected: `ROMERAL.exe` present. (This still only proves the build succeeds, not that `--emitir-venta` behaves correctly on Windows — there's no automated functional check possible without a running Facturacion.cl test sale, which this plan's Global Constraints forbid. Say so plainly in the PR regardless of outcome.)

- [ ] **Step 4: Revert the temporary trigger**

Change `.github/workflows/build-desktop-exe.yml` back to:
```yaml
on:
  workflow_dispatch:
```

- [ ] **Step 5: Update `desktop/README.md`'s "Estado actual" warning**

Replace the paragraph added in PR #3 ("el `.exe` generado así todavía NO puede emitir boletas...") with an accurate status: the dispatch mechanism is fixed and unit-tested, the build succeeds on real Windows (per Step 2), but nobody has exercised `--emitir-venta` against a real or even a sandboxed Facturacion.cl response from the frozen `.exe` — that still needs a deliberate, supervised test sale, authorized by Nico, before this is trusted for real operation. Keep the "no instalar sin probar antes" caution; remove the "no puede emitir boletas" framing, since that's no longer accurate.

- [ ] **Step 6: Run the full suite once more**

Run: `pytest desktop/ -v`
Expected: PASS (36 tests).

- [ ] **Step 7: Commit**

```bash
git add .github/workflows/build-desktop-exe.yml desktop/README.md
git commit -m "docs(desktop): update .exe emission status after the frozen re-launch fix and a real Windows build"
```
