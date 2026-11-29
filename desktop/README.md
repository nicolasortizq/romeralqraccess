# ROMERAL - Aplicación de acceso

Aplicación de escritorio para la venta de entradas y el canje en el acceso de Valle del Romeral. Registra ventas presenciales y entradas online con QR, y emite boletas electrónicas (DTE 39) a través de Facturacion.cl.

## Instalación y ejecución en Windows

1. Ejecuta `INSTALAR_WINDOWS.bat` una vez, para crear el entorno virtual e instalar las dependencias de `requirements_windows.txt`.
2. Ejecuta `CONFIGURAR_IMPRESORA_WINDOWS.bat` para elegir la impresora térmica de 80 mm.
3. Abre la aplicación con `Abrir_en_Windows.bat`.
4. Si vas a dejar la venta online automática activa, usa `ACTIVAR_VENTAS_AUTOMATICAS_Windows.bat`.

**Pendiente:** `CONFIGURAR_IMPRESORA_WINDOWS.bat` y `ACTIVAR_VENTAS_AUTOMATICAS_Windows.bat` invocan `Configurar_Impresora_Windows.py` y `ACTIVAR_VENTAS_AUTOMATICAS.py`, que todavía no se copiaron a `desktop/` (sí existen en `mock/ROMERAL_v2_10_19/`). Hasta que se restauren, esos dos pasos no van a funcionar en esta copia; usa la versión original para configurar la impresora y activar la venta automática mientras tanto.

## Generar el `.exe` sin un PC Windows

También se puede generar el `.exe` de Windows sin tener un PC Windows a mano, usando GitHub Actions:

1. En GitHub, ve a la pestaña **Actions** del repositorio.
2. Elige el workflow **"Build desktop .exe"** en la lista de la izquierda.
3. Presiona **Run workflow**.
4. Cuando termine, descarga el artifact del run — es una carpeta `ROMERAL` comprimida, no un solo archivo; hay que descomprimirla completa.
5. Crea un acceso directo en el escritorio del PC de caja que apunte a `ROMERAL.exe`, dentro de esa carpeta. El cajero usa ese acceso directo y nunca interactúa con el resto de los archivos de la carpeta.
6. La primera vez que se abra, Windows va a mostrar la advertencia de "editor desconocido": es esperado, porque el `.exe` no está firmado digitalmente (firmarlo tiene costo y queda como mejora futura, ver `docs/PROYECTO.md`).

## Instalación y ejecución en Mac

Mac se usa para desarrollo y pruebas, no para la caja en producción. Para la instalación completa paso a paso (incluida la trampa conocida de Homebrew con `python-tk@3.12`), sigue `docs/guia_prueba_desktop_fase1.html`.

1. Abre la aplicación con `Abrir_en_Mac.command`.
2. `Abrir_Emision_Controlada_Mac.command` abre una herramienta aparte para emitir manualmente la boleta de **una** venta ya existente cuando la emisión automática falló. No es el flujo normal de caja: úsala solo para resolver un caso puntual, con la venta ya guardada en la base.

## Cómo correr las pruebas

Desde la raíz del repositorio:

```bash
pip install -r desktop/requirements-dev.txt
pytest desktop/ -v
```

## Carpeta `legacy/`

`legacy/` guarda el historial de versiones anteriores de esta aplicación, para consulta:

- `legacy/release_notes/`: las notas de cada versión, desde la v1.18 hasta la v2.10.19 (los antiguos archivos `LEER_PRIMERO_*` y `LEEME*`).
- `legacy/scripts/`: lanzadores de diagnóstico y pruebas puntuales de versiones anteriores, que ya no funcionan (apuntan a archivos que no existen en esta copia).

Nada de lo que hay en `legacy/` se debe ejecutar ni instalar.

## Historial de cambios

Ver `CHANGELOG.md` para el historial de versiones, resumido a partir de `legacy/release_notes/`.
