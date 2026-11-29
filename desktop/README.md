# ROMERAL - Aplicación de acceso

Aplicación de escritorio para la venta de entradas y el canje en el acceso de Valle del Romeral. Registra ventas presenciales y entradas online con QR, y emite boletas electrónicas (DTE 39) a través de Facturacion.cl.

## Instalación y ejecución en Windows

1. Ejecuta `INSTALAR_WINDOWS.bat` una vez, para crear el entorno virtual e instalar las dependencias de `requirements_windows.txt`.
2. Ejecuta `CONFIGURAR_IMPRESORA_WINDOWS.bat` para elegir la impresora térmica de 80 mm.
3. Abre la aplicación con `Abrir_en_Windows.bat`.
4. Si vas a dejar la venta online automática activa, usa `ACTIVAR_VENTAS_AUTOMATICAS_Windows.bat`.

## Instalación y ejecución en Mac

Mac se usa para desarrollo y pruebas, no para la caja en producción.

1. Abre la aplicación con `Abrir_en_Mac.command`.
2. `Abrir_Emision_Controlada_Mac.command` abre una herramienta aparte para emitir manualmente la boleta de **una** venta ya existente cuando la emisión automática falló. No es el flujo normal de caja: úsala solo para resolver un caso puntual, con la venta ya guardada en la base.

## Cómo correr las pruebas

```bash
pip install -r requirements-dev.txt
pytest desktop/ -v
```

## Carpeta `legacy/`

`legacy/` guarda el historial de versiones anteriores de esta aplicación, para consulta:

- `legacy/release_notes/`: las notas de cada versión, desde la v2.1 hasta la v2.10.19 (los antiguos archivos `LEER_PRIMERO_*` y `LEEME*`).
- `legacy/scripts/`: lanzadores de diagnóstico y pruebas puntuales de versiones anteriores, que ya no funcionan (apuntan a archivos que no existen en esta copia).

Nada de lo que hay en `legacy/` se debe ejecutar ni instalar.

## Historial de cambios

Ver `CHANGELOG.md` para el historial de versiones, resumido a partir de `legacy/release_notes/`.
