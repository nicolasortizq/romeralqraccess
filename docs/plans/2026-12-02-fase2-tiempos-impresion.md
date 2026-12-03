# Fase 2 - Bajar el tiempo de venta a boleta impresa - Plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Objetivo:** reducir el tiempo entre REGISTRAR VENTA y la boleta en la cola de impresión, sobre todo en la primera venta después de abrir la app, sin tocar la emisión del DTE.

**Arquitectura:** tres cambios chicos en el camino de impresión, cada uno con sus tests. Ninguno cambia qué se emite, cuántas veces ni con qué datos. Solo cambian cuándo se consulta la lista de impresoras, qué se precarga al abrir la app y cuándo se hace la primera consulta del PDF oficial.

**Stack:** Python 3.12, Tkinter, pytest. Rama `fase2-v2-10-23` (worktree `~/dev/valleromeral/worktrees/fase2-v2-10-23`).

**Spec:** análisis de `romeral_diagnostico_etapas.jsonl` y `romeral_tiempos_impresion.jsonl` del PC del acceso (192 ventas, 21-11 al 01-12-2026), aprobado por Nico el 2-12-2026:

- Mandar a la cola tarda 0,38 s si la impresión anterior fue hace menos de 75 s y 2,8 s si no. La diferencia es PowerShell `Get-Printer`, porque la lista de impresoras se guarda solo 60 s.
- La primera venta después de abrir la app tarda 13 a 16 s, contra unos 7,5 s normales. PowerShell en frío tarda 8 a 10 s y la primera boleta térmica (PyMuPDF) 1,0 a 1,7 s, contra 0,06 s.
- La primera consulta del PDF oficial, hecha apenas termina la emisión, falla 191 de 192 veces. Cada consulta tarda unos 0,8 s.
- Nico descartó imprimir una prueba en papel al abrir la app. La precarga se hace sin imprimir.

## Resumen de tareas

1. La lista de impresoras se guarda toda la jornada y se vuelve a pedir solo si la impresora configurada no aparece.
2. Precarga al abrir la app, sin imprimir: lista de impresoras y PyMuPDF.
3. Primera consulta del PDF oficial después de una espera inicial de 1 segundo.

## Restricciones globales

- Nunca emitir boletas reales desde tests. Ningún test llama a Facturacion.cl ni lanza PowerShell o SumatraPDF de verdad.
- La emisión del DTE no cambia: ni `_comando_emision`, ni `EMISION_REAL_CONTROLADA.py`, ni el número de intentos SOAP (uno por venta).
- La recuperación del PDF nunca reintenta la emisión.
- Ninguna precarga puede impedir que la app abra, que una venta se registre o que se imprima. Todo error de precarga se ignora; la impresión real vuelve a validar.
- `config()` de `romeral.py` usa una conexión SQLite atada al hilo principal. Nunca llamarla desde un hilo secundario.
- PyMuPDF no es seguro para uso concurrente. La precarga solo importa `fitz`, sin abrir ni crear documentos.
- Los tests nunca importan el módulo real `romeral` (ver `desktop/conftest.py`).
- Sin cambios de esquema SQLite. Interfaz en español; código, comentarios y commits en inglés.
- El formato de `romeral_tiempos_impresion.jsonl` y `romeral_diagnostico_etapas.jsonl` no cambia, para poder comparar con los archivos anteriores.

## Foco de revisión

1. **Se cambió la impresora en Windows y la lista guardada quedó vieja.** La impresión tiene que volver a pedir la lista y funcionar al primer intento, sin que el cajero haga nada. Lo cubre la Tarea 1.
2. **La impresora está apagada o desconectada al abrir la app.** La app abre igual y no muestra ningún error por la precarga. Lo cubre la Tarea 2.
3. **Venta registrada en el primer segundo, con la precarga todavía corriendo.** La precarga no toca PyMuPDF más allá del `import`, así que no puede chocar. Lo cubre la Tarea 2.
4. **El PDF no está listo ni después de la espera inicial.** Siguen los mismos reintentos de siempre y el mismo mensaje final. Lo cubre la Tarea 3.
5. **El `.exe` relanzado con `--emitir-venta`.** Ese proceso no abre ventana y no debe precargar nada. Lo cubre la Tarea 2: la precarga vive en `Romeral.__init__`, que ese camino no ejecuta.

---

### Task 1: Lista de impresoras para toda la jornada

**Archivos:**
- Modificar: `desktop/impresion_windows.py` (`_IMPRESORAS_CACHE`, `impresoras_windows`, `elegir_impresora`, `enviar_pdf_windows`)
- Test: `desktop/tests/test_impresion_windows.py`
- Modificar: `desktop/CHANGELOG.md` (una línea en el bloque "Cambios de esta integración" de v2.10.23)

**Interfaces:**
- Produce: `elegir_impresora(configurada=None, forzar=False) -> str`. Con `forzar=True`, vuelve a pedir la lista a Windows.
- Produce: la constante `DURACION_CACHE_IMPRESORAS_SEGUNDOS = 12 * 60 * 60`, que reemplaza los 60 s escritos a mano.

- [ ] **Paso 1: escribir los tests que fallan** (con el `subprocess.run` falso y la limpieza del caché que ya usa el archivo)

```python
def test_printer_list_is_reused_for_hours(monkeypatch):
    # first call runs PowerShell; a second call 2 hours later (fake time.monotonic) does not
    assert llamadas_powershell == 1

def test_configured_printer_missing_from_cache_refreshes_once(monkeypatch):
    # cache holds ['Otra']; Windows now returns ['POS-80']
    assert elegir_impresora('POS-80') == 'POS-80'  # via enviar_pdf_windows path, see below
    assert llamadas_powershell == 1

def test_enviar_pdf_refreshes_printer_list_when_configured_printer_missing(monkeypatch, tmp_path):
    # cache ['Otra'], Windows returns ['POS-80'], fake SumatraPDF ok -> prints to 'POS-80'

def test_enviar_pdf_still_fails_clearly_if_printer_really_missing(monkeypatch, tmp_path):
    # cache and Windows both ['Otra'] -> RuntimeError mentioning 'POS-80'; PowerShell called once for the refresh
```

- [ ] **Paso 2: correr y comprobar que fallan.** `cd desktop && python3 -m pytest tests/test_impresion_windows.py -q`

- [ ] **Paso 3: implementar.**
  - `impresoras_windows` usa `DURACION_CACHE_IMPRESORAS_SEGUNDOS`.
  - `elegir_impresora` acepta `forzar`.
  - En `enviar_pdf_windows`, si `elegir_impresora(impresora)` lanza `RuntimeError`, se reintenta una vez con `forzar=True` antes de fallar.
  - Si SumatraPDF devuelve error, se invalida el caché (`hasta = 0.0`) antes de lanzar el error, para que la impresión siguiente pida la lista de nuevo.
  - La precarga `preparar_impresora_en_paralelo` no cambia.

- [ ] **Paso 4: correr la suite completa y ruff** sobre los archivos tocados. No se agregan hallazgos nuevos a `impresion_windows.py`.

- [ ] **Paso 5: commit** `perf(desktop): keep the Windows printer list for the whole day and refresh it only on a miss`

### Task 2: Precarga al abrir la app, sin imprimir

**Archivos:**
- Modificar: `desktop/impresion_windows.py` (función nueva)
- Modificar: `desktop/romeral.py` (`Romeral.__init__`, junto al `self.after(3000,self.actualizar_folios_background)` existente)
- Test: `desktop/tests/test_impresion_windows.py`
- Modificar: `desktop/CHANGELOG.md` (una línea)

**Interfaces:**
- Consume: `preparar_impresora_en_paralelo(impresora)` (ya existe) y el caché de la Task 1.
- Produce: `calentar_al_iniciar(impresora=None, es_windows=None) -> None`. Si `es_windows` es `None`, usa `os.name == 'nt'`. Hace `import fitz` y, solo en Windows, llama a `preparar_impresora_en_paralelo(impresora)`. Nunca lanza errores ni imprime.

- [ ] **Paso 1: escribir los tests que fallan**

```python
def test_calentar_imports_fitz_and_warms_printer_on_windows(monkeypatch):
    # fake preparar_impresora_en_paralelo records its argument
    calentar_al_iniciar('POS-80', es_windows=True)
    assert llamadas == ['POS-80'] and 'fitz' in sys.modules

def test_calentar_skips_printer_off_windows(monkeypatch):
    calentar_al_iniciar('POS-80', es_windows=False)
    assert llamadas == []

def test_calentar_swallows_any_error(monkeypatch):
    # preparar_impresora_en_paralelo raises Exception('x'); fitz import made to fail via monkeypatch of builtins.__import__ for 'fitz'
    calentar_al_iniciar('POS-80', es_windows=True)  # no raise

def test_startup_warmup_reads_config_on_main_thread():
    # source-level, same pattern as test_preparar_cola_thread_does_not_call_config:
    # the function body that runs in the warm-up thread contains no 'config('
```

- [ ] **Paso 2: correr y comprobar que fallan.**

- [ ] **Paso 3: implementar.**
  - En `impresion_windows.py`, `calentar_al_iniciar` con `try/except Exception` alrededor de cada parte, con un comentario que explique por qué solo importa `fitz` (PyMuPDF no es seguro para uso concurrente y una venta temprana puede estar armando su boleta).
  - En `romeral.py`, programar con `self.after(1500, ...)` un método que:
    - lea `config('impresora_80mm')` en el hilo principal;
    - lance un hilo `daemon` que llame a `calentar_al_iniciar(nombre)`;
    - todo dentro de `try/except Exception: pass`.

    Va después de crear la UI, para que la ventana se vea de inmediato.

- [ ] **Paso 4: correr la suite completa** (incluye `test_app_startup.py`, que abre la ventana real y debe seguir mostrando `STARTUP_OK`), `py_compile` de `romeral.py` y ruff sobre los archivos nuevos o tocados que no sean `romeral.py`.

- [ ] **Paso 5: commit** `perf(desktop): warm the printer lookup and PyMuPDF at startup, without printing`

### Task 3: Espera inicial antes de la primera consulta del PDF

**Archivos:**
- Modificar: `desktop/recuperacion_automatica.py`
- Test nuevo: `desktop/tests/test_recuperacion_automatica.py`
- Modificar: `desktop/CHANGELOG.md` (una línea)

**Interfaces:**
- Produce: la constante `ESPERA_INICIAL_SEGUNDOS = 1.0`. `recuperar_con_espera(venta_id, notificar=None, dormir=time.sleep, obtener=recuperar)` mantiene la misma firma y llama a `dormir(ESPERA_INICIAL_SEGUNDOS)` una vez antes de la primera consulta.

- [ ] **Paso 1: escribir los tests que fallan.** Usan `dormir` y `obtener` falsos, y `tmp_path` para el PDF (un archivo que empieza con `b'%PDF-'`). `_log_tiempo` se parchea para no escribir en `~/Documents`.

```python
def test_waits_before_first_query():
    # records call order: ['dormir 1.0', 'obtener'] on immediate success
def test_retry_schedule_after_first_failure_is_unchanged():
    # first obtener raises RuntimeError('El enlace no devolvió un PDF oficial válido'), second succeeds
    # dormir calls == [1.0, 0.5]
def test_non_transient_error_stops_without_more_queries():
    # obtener raises RuntimeError('credenciales inválidas') -> RuntimeError raised, obtener called once, dormir == [1.0]
def test_gives_up_after_all_attempts_with_same_message():
    # always transient -> RuntimeError containing 'NO registrar otra venta'; obtener called len(ESPERAS_SEGUNDOS)+1 times
```

- [ ] **Paso 2: correr y comprobar que fallan.**

- [ ] **Paso 3: implementar.** Una línea antes del ciclo, con un comentario que cite el dato: la consulta inmediata falló 191 de 192 veces y cada consulta cuesta unos 0,8 s. `ESPERAS_SEGUNDOS` no cambia. El formato de `_log_tiempo` no cambia.

- [ ] **Paso 4: correr la suite completa y ruff** sobre el archivo nuevo y `recuperacion_automatica.py` (sin hallazgos nuevos).

- [ ] **Paso 5: commit** `perf(desktop): wait one second before the first official PDF query`
