# Fase 2 - Arreglos chicos: mensaje de error del acceso, .bat rotos y guía antigua - Plan de implementación

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Objetivo:** cerrar tres pendientes de la prueba del 1 de diciembre (8, 10 y 11 de la lista del 2 de diciembre).

**Arquitectura:**
- El texto de los errores al consultar el servidor de entradas online se arma en una función pura de `ventas_online.py`, que se puede testear, y `romeral.py` solo la muestra.
- Los dos scripts que faltan se copian tal cual desde la versión de Rodrigo, con un test que impide que un `.bat` vuelva a apuntar a un archivo inexistente.
- La guía antigua se corrige y se marca como histórica.

**Stack:** Python 3.12, Tkinter, requests, pytest. Rama `fase2-v2-10-23`.

**Spec:** `docs/plans/2026-12-01-prueba-puerta-rodrigo.md` (pendientes 2 y 4) y la lista de pendientes acordada con Nico el 2-12-2026.

## Resumen de tareas

1. Mensaje claro cuando falla la consulta al servidor de entradas online.
2. Restaurar los scripts de impresora y de activación que usan los `.bat`.
3. Corregir la guía antigua y marcarla como histórica.

## Restricciones globales

- Nunca emitir boletas reales desde tests ni llamar a Facturacion.cl. Los tests de HTTP usan `requests_mock`, como `tests/test_ventas_online.py`.
- Los tests nunca importan el módulo real `romeral` (ver `desktop/conftest.py`).
- `mock/` es de solo lectura: se copia desde ahí, nunca se edita.
- Interfaz y documentación en español. Código, identificadores, comentarios y commits en inglés.
- Sin cambios de esquema SQLite.
- Los mensajes para el cajero son en palabras simples, sin nombres de clases de Python salvo como último recurso.

## Foco de revisión

1. **Faltan `acceso_api_url` o `acceso_terminal_key`.** El cajero ve que falta configurar el acceso, no "RuntimeError". Tarea 1.
2. **La clave del terminal fue cambiada o es incorrecta (HTTP 401 o 403).** El cajero ve que el servidor rechazó la clave. Tarea 1.
3. **Sin internet o el servidor no responde.** El cajero ve que no hay conexión y que puede reintentar. Tarea 1.
4. **Un `.bat` apunta a un `.py` que no existe.** Un test lo detecta. Tarea 2.
5. **Alguien sigue la Parte 3 de la guía antigua.** Ya no lee que el `.exe` crea su propia base de datos, y sabe que primero hay que cargar la configuración. Tarea 3.

---

### Task 1: Mensaje claro cuando falla la consulta al servidor

**Archivos:**
- Modificar: `desktop/ventas_online.py`
- Modificar: `desktop/romeral.py` (`_lookup_seguro` dentro de `panel_qr_online`, cerca de la línea 1170, y cualquier otro `messagebox` de ese panel que hoy muestre `type(exc).__name__` para una llamada a `ventas_online`)
- Test: `desktop/tests/test_ventas_online.py`

**Interfaces:**
- Produce: `class ConfiguracionAccesoFaltante(RuntimeError)`, que lanzan `_base_url()` y `_headers()` en vez de `RuntimeError` (con los mismos textos de hoy).
- Produce: `mensaje_error_backend(exc: Exception) -> str`, que devuelve el texto exacto para el cajero:
  - `ConfiguracionAccesoFaltante`: `'Falta configurar el acceso a las entradas online (dirección del servidor o clave del terminal). Avisa a Nico.'`
  - `requests.HTTPError` con respuesta 401 o 403: `'El servidor rechazó la clave de este terminal. Puede estar mal cargada o haber sido cambiada. Avisa a Nico.'`
  - `requests.ConnectionError` o `requests.Timeout`: `'No hay conexión con el servidor de entradas online. Revisa internet e inténtalo de nuevo.'`
  - Cualquier otro error: `f'No se pudo consultar el servidor ({type(exc).__name__}). Inténtalo de nuevo; si se repite, avisa a Nico.'`

- [ ] **Paso 1: escribir los tests que fallan**

```python
def test_missing_terminal_key_raises_config_error(monkeypatch): ...  # _config returns None for the key -> ConfiguracionAccesoFaltante
def test_message_for_missing_config(): ...
def test_message_for_rejected_key_401(requests_mock): ...  # lookup_ticket against a 401 -> HTTPError -> message
def test_message_for_rejected_key_403(requests_mock): ...
def test_message_for_no_connection(requests_mock): ...  # exc=requests.ConnectionError
def test_message_for_timeout(requests_mock): ...  # exc=requests.Timeout
def test_message_for_other_error_keeps_type_name(): ...  # ValueError -> contains 'ValueError'
def test_config_error_is_still_a_runtime_error(): ...  # callers catching RuntimeError keep working
```

Los mensajes se comparan con el texto exacto de arriba.

- [ ] **Paso 2: correr y comprobar que fallan.** `cd desktop && python3 -m pytest tests/test_ventas_online.py -q`
- [ ] **Paso 3: implementar** en `ventas_online.py`. En `romeral.py`, `_lookup_seguro` muestra `ventas_online.mensaje_error_backend(exc)` como texto de la advertencia. Revisar el resto de `panel_qr_online` (por ejemplo la búsqueda por pedido o correo) y usar la misma función donde se muestre un error de una llamada a `ventas_online`. El texto de `canje_online.py:111`, que ocurre después de enviar el canje y advierte que la entrada puede o no haberse canjeado, no cambia.
- [ ] **Paso 4: suite completa, `py_compile` de `romeral.py` y ruff** sobre `ventas_online.py` y el test, sin hallazgos nuevos.
- [ ] **Paso 5: commit** `fix(desktop): explain backend lookup failures in plain words instead of the exception name`

### Task 2: Restaurar los scripts que usan los .bat

**Archivos:**
- Crear: `desktop/Configurar_Impresora_Windows.py` (copia exacta de `mock/ROMERAL_v2_10_23/Configurar_Impresora_Windows.py`)
- Crear: `desktop/ACTIVAR_VENTAS_AUTOMATICAS.py` (copia exacta de `mock/ROMERAL_v2_10_23/ACTIVAR_VENTAS_AUTOMATICAS.py`)
- Test nuevo: `desktop/tests/test_bat_scripts.py`
- Modificar: `desktop/README.md` (quitar el párrafo "**Pendiente:** ..." que dice que esos dos scripts faltan)
- Modificar: `desktop/CHANGELOG.md` (una línea en el bloque de cambios de esta integración de v2.10.23)

- [ ] **Paso 1: escribir el test que falla**

```python
def test_every_python_script_called_by_a_bat_exists():
    # for every desktop/*.bat (not legacy/), find tokens ending in '.py' and assert desktop/<name> exists
```

- [ ] **Paso 2: correr y comprobar que falla** (hoy faltan los dos archivos).
- [ ] **Paso 3: copiar los dos archivos con `cp`**, sin editarlos, y comprobar con `cmp` que son idénticos al mock. No se importan en tests: `Configurar_Impresora_Windows.py` ejecuta código al importarse.
- [ ] **Paso 4: suite completa.** Comprobar que `romeral.spec` no los incluye: son herramientas de la instalación por código, no del `.exe`.
- [ ] **Paso 5: commit** `fix(desktop): restore the printer setup and sales activation scripts the .bat files call`

### Task 3: Guía antigua corregida e histórica

**Archivos:**
- Modificar: `docs/guia_prueba_desktop_fase1.html`

- [ ] **Paso 1: aviso al principio.** Arriba de la primera tarjeta, una caja `warn` que diga que esta guía es el registro de las pruebas de noviembre y diciembre, y que para instalar y probar el `.exe` ahora se usa `docs/guia_prueba_en_vivo_exe.html`.
- [ ] **Paso 2: Parte 3.**
  - Quitar la frase de que el `.exe` "va a crear su propia base de datos". En su lugar: el `.exe` usa siempre `Documentos\ROMERAL_Datos\romeral.sqlite3`, la misma base, configuración, folios y cierres que la instalación normal, y no hay que abrir las dos al mismo tiempo.
  - Agregar al comienzo de la Parte 3 una caja `warn`: antes de abrir el `.exe` tiene que estar cargada la configuración del acceso (Parte 2, paso 6, o la Parte 0 de la guía nueva); si no, el escaneo falla.
  - Si la Parte 3 dice que el `.exe` "nunca se ha ejecutado en Windows", actualizarlo: ya se probó el 1 de diciembre.
- [ ] **Paso 3: revisar** que no se agreguen casillas ni cambie el orden de las existentes, porque su estado se guarda por posición en el navegador. Validar el HTML con `html.parser`.
- [ ] **Paso 4: commit** `docs: mark the old test guide as historical and fix its .exe section`
