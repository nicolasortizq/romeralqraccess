# Prueba en la puerta con Rodrigo (1 de diciembre de 2026)

Registro de la sesión de pruebas de las Fases 1 y 2 en el PC real del acceso (Windows, vía AnyDesk), y lista de lo que queda por arreglar. Punto de partida para la sesión de feedback del 2 de diciembre.

## Resumen de pendientes

1. Sacar las claves de terminal de `docs/guia_prueba_desktop_fase1.html`.
2. Corregir la guía: la Parte 3 asume la Parte 2, y el `.exe` no crea su propia base.
3. Cargar la configuración del acceso sin Python (desde "Opciones"). Mock primero.
4. Mensaje de error claro cuando falta configuración (hoy dice solo "RuntimeError").
5. Ícono de la ventana Tkinter (barra de título y de tareas). Diferido.
6. Ícono definitivo con el logo en alta resolución (Nico lo pide a Rodrigo).
7. Fusionar la rama `fase2-exe-icon` a `main`.
8. Analizar los archivos de tiempos del PC del acceso (Parte 4).
9. Anular las boletas reales 26384 y 26385 con el contador.
10. Checklist de la Parte 5 que no se alcanzó a cubrir.
11. Reactivar el webhook de WooCommerce y hacer el primer pedido real (Tarea 21, último paso).

## Qué se probó y cómo salió

| Prueba | Resultado |
|---|---|
| `.exe` de PyInstaller en Windows real (Parte 3) | Abre y funciona igual que la versión normal. |
| Escaneo de QR con la pistola 2D | Lee bien el código. |
| Canje online con emisión de boleta real, desde código fuente | Funciona. Folio 26384, impreso. |
| Canje online con emisión de boleta real, desde el `.exe` | Funciona. Folio 26385, impreso, registrado en el backend. |
| Cierre de caja con canje online | Correcto, línea "Online" separada. |
| Entrada anulada (CANCELLED) | Probado en la puerta. |
| Entrada fuera de temporada (`valid_until` vencido) | Probado en la puerta. |

Tiempo entre canje y folio registrado en el backend: unos 16 segundos (primer canje). Sirve de referencia para la meta de velocidad de la Fase 2.

## Problemas encontrados

### Configuración del acceso ausente

Al abrir el `.exe` directamente, sin pasar por la Parte 2, el escaneo falló con "No se pudo consultar el backend: RuntimeError". La causa: faltaban `acceso_api_url` y `acceso_terminal_key` en la tabla `config` de la base SQLite. Se resolvió clonando el repo y corriendo `configurar.py`.

De aquí salen tres arreglos:

- **Guía (pendiente 2).** La Parte 3 no dice que primero hay que cargar la configuración. Además, el paso 4 afirma que el `.exe` "va a crear su propia base de datos", lo que es falso. La ruta es siempre `Documentos\ROMERAL_Datos\romeral.sqlite3` (`romeral.py`, `APP_DIR`), así que el `.exe` comparte ventas, folios, cierres y configuración con la instalación normal. Hay que decirlo, y advertir que no se abran las dos apps al mismo tiempo.
- **Configuración sin Python (pendiente 3).** Con el `.exe`, el PC del acceso puede no tener Python, y hoy `configurar.py` es la única forma de cargar la clave. Propuesta: una opción en "Opciones" protegida con la clave de supervisor. Es una pantalla nueva, así que parte como mock en `mock/frames/`.
- **Mensaje de error (pendiente 4).** `romeral.py`, cerca de la línea 1135, muestra solo `type(exc).__name__`. Cuando el error es de configuración ("Falta configurar acceso_terminal_key"), el mensaje debería decirlo en palabras simples.

### Claves de terminal publicadas

El repositorio es público y `docs/guia_prueba_desktop_fase1.html` traía en texto plano las claves de "Acceso 1" y "Prueba Mac Nico". Además quedan en el historial de Git.

Hecho el 1 de diciembre:

- Clave de "Acceso 1" cambiada con `create_terminal "Acceso 1" --rotate`. Comprobado con la API: la anterior da 401 y la nueva funciona. La clave nueva se entregó solo por chat y **no está en ningún archivo del repo**.
- Terminal "Prueba Mac Nico" desactivado. Para volver a usarlo, `create_terminal "Prueba Mac Nico" --rotate`.

Pendiente: quitar las claves de la guía y usar un texto de ejemplo (pendiente 1), y confirmar que el PC del acceso quedó con la clave nueva.

### Enlaces de descarga rotos

La guía apuntaba al zip de la rama `fase1-online-qr`, que se borró al fusionar con `main`. Corregido localmente para que apunte a `main`; falta hacer commit (va junto con el pendiente 2).

## Boletas reales emitidas en la prueba

El QR usado (`VR1V4PBA0DD7XSPI00OFJ5ZLB`) es del pedido #10242, la compra del 29/11 hecha con Webpay en modo sandbox y la tarjeta de prueba de Transbank. No entró plata. Igual se emitieron dos boletas reales por $30.000:

- Folio **26384**, canje desde la instalación por código fuente.
- Folio **26385**, canje desde el `.exe`.

Ambas hay que anularlas con el contador, probablemente con nota de crédito (pendiente 9). Nico autorizó las dos emisiones sabiendo esto.

Estado final del pedido #10242 en producción, por decisión de Nico: REDEEMED, boleta ISSUED, folio 26385, canjeado por rodrigo en `acceso-1`, vigente hasta el 28/02/2027. Cada cambio manual quedó como evento `MANUAL_RESET` en el historial del ticket, con el estado anterior y el motivo.

## Ícono del `.exe`

Rama `fase2-exe-icon`, ya subida a GitHub y con el build verde (run 46789961783). `desktop/assets/romeral.ico` usa el logo completo del sitio, sin recortar, como pidió Nico. Es de 270×270 y su texto no se lee en tamaños chicos.

- Pendiente 5: ícono de la ventana Tkinter (`iconbitmap` en `romeral.py`). Nico lo dejó para más adelante.
- Pendiente 6: con el logo original en alta resolución, rehacer el ícono. En la prueba, el círculo de la montaña recortado se veía mejor en 16 a 64 px.
- Pendiente 7: falta ver el ícono en Windows y fusionar a `main`.

## Acceso al VPS

Desde el 1 de diciembre, Claude entra al VPS con llave SSH desde el Mac de Nico, con el alias `romeral-vps` en `~/.ssh/config` (puerto 22022, usuario root). No se usa contraseña.

## Para la sesión del 2 de diciembre

Traer:

- Lo que Rodrigo comentó de las pantallas (canje, anulada, fuera de temporada) y cualquier mensaje confuso.
- Cómo se ve el ícono nuevo en Windows.
- Los dos archivos de tiempos de `Documentos\ROMERAL_Datos`: `romeral_diagnostico_etapas.jsonl` y `romeral_tiempos_impresion.jsonl`. Dejarlos fuera del repo.
- Confirmación de que el PC del acceso quedó con la clave nueva.
- Si hay logo en alta resolución.
- Qué dijo el contador sobre las boletas 26384 y 26385.
