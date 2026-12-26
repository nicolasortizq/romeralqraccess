# Pendientes al 2 de diciembre de 2026

Estado al cierre del 2 de diciembre:

- La v2.10.23 está en `main` (PR #4) y el arreglo del User-Agent de WooCommerce también (PR #5, desplegado en el servidor).
- El `.exe` final está instalado en el PC del acceso y probado en vivo con Rodrigo.
- El webhook de WooCommerce quedó activo.

Esta lista reemplaza la de `2026-12-01-prueba-puerta-rodrigo.md`.

## Urgentes (antes de que el flujo online quede sin vigilancia)

1. **Respaldos de la base de producción.** Hoy no existe ninguno.
   - `deploy/crontab.txt` nunca se instaló en el servidor, y `rclone` no está instalado.
   - Decisión de Nico: los respaldos van a Google Drive, como dice el diseño. Pasos:
     1. Crear una cuenta de servicio de Google con acceso a una carpeta de Drive (Nico).
     2. Instalar `rclone` en el servidor y configurar el remoto `gdrive-backup` con el archivo de la cuenta de servicio, fuera del repo.
     3. Probar `deploy/backup_db.sh` a mano.
     4. Instalar la línea del respaldo del crontab para el usuario `romeral`.
2. **Programar `reconcile_orders` cada 10 minutos** (la primera línea de `deploy/crontab.txt`, para el usuario `romeral`).
   - Hacerlo **desde el 3 de diciembre**, no antes. El pedido real #10259 (pagado el 2 de diciembre a las 19:49, con el webhook en pausa) sale de la ventana de 6 horas a la 01:50 del día 3. Si se programa antes, el cliente recibe un QR, y Nico decidió que no lleve entrada: Rodrigo lo atiende como antes.
   - Después de instalarlo, revisar `backend/logs/reconcile_orders.log` en el servidor.

## Operación

3. **Anular con el contador las boletas reales emitidas en pruebas.** Son por entradas sin pago real:
   - Folios **26384** y **26385**: pedido #10242, compra en modo sandbox.
   - Folios **26386**, **26387** y **26388**: entradas de prueba #PRUEBA-EXE-1 y #PRUEBA-EXE-2 (pedidos ficticios 900002 y 900003).
4. **Avisar a Rodrigo:** con el webhook activo, cualquier pedido pagado que se modifique en WooCommerce (por ejemplo, marcar como "Completado" un pedido antiguo) genera su entrada y le envía el QR al cliente. Los pedidos pagados mientras el webhook estuvo en pausa se atienden como antes y no reciben entrada (decisión de Nico).
5. **Confirmar con el contador** que emitir la boleta al canjear, y no al pagar, está bien tributariamente.
6. **Medir tiempos:** traer del PC del acceso `romeral_diagnostico_etapas.jsonl` y `romeral_tiempos_impresion.jsonl` después de unas 10 ventas con el `.exe` nuevo, y compararlos con el análisis del 2 de diciembre.
   - Antes: mediana de 7,7 s por venta, y de 13 a 16 s para la primera venta después de abrir la app.
   - Ojo: el tiempo de `PDF_RECUPERADO` ahora incluye una espera inicial de 1,3 s.

## Pruebas que faltan (Parte 5 de la guía antigua)

7. Escanear con sol directo, escanear dos veces el mismo QR y cortar internet a mitad de un canje.
8. Procedimiento escrito para cuando no hay internet en el acceso.

## Aplicación de escritorio

9. **Cargar la configuración sin Python:** una pantalla en "Opciones" protegida con la clave de supervisor. Es pantalla nueva, así que parte como mock. El PC del acceso ya no tiene el repo ni Python, salvo que se vuelva a clonar como respaldo.
10. **Restos de la Fase 2:**
    - ordenar `romeral.py` en módulos;
    - configurar ruff para todo el proyecto;
    - tests para `VALIDACION_DTE39.py` y `RESPUESTAS_SOAP_DTE.py`;
    - logs rotativos;
    - migraciones numeradas de SQLite;
    - una meta de velocidad concreta.
11. **Logo:** emblema en alta resolución para el ícono, si aparece.

## No bloquean

12. Confirmar que DKIM quedó activo en Google Workspace.
13. Dar a los correos propios de WooCommerce el mismo estilo que el correo del QR. Lo hace Nico en wp-admin.
14. Acordar con Rodrigo cómo se entregan sus cambios a la app, para no integrar versiones nuevas a mano.

## Próxima versión del escritorio (v2.10.26)

Agregado el 15 de diciembre, después de instalar la v2.10.24 (botones REEMITIR BOLETA y ANULAR VENTA en Control DTE). Decisión de Nico: no se hace ahora. La v2.10.25 se usó para el aviso "NO SIRVE HOY" al escanear.

15. **Guardar el error real de un envío DTE 39 incierto.** Cuando la llamada `Procesar` a Facturacion.cl falla, `EMISION_REAL_CONTROLADA.py` marca el envío INCIERTO y descarta la excepción original (`raise ... from None`), así que no queda registro de qué pasó. Así ocurrió con la venta 420, que no tiene `romeral_soap_respuesta_venta_420.xml`. El cambio guarda el tipo y el mensaje del error en `eventos_dte` de la venta, sin tocar el envío ni su resultado. Si el proceso se corta por el límite de 100 s de la caja (`TimeoutExpired`), también se registra.
    - Para la 420, todavía se puede saber qué pasó con sus líneas de `romeral_diagnostico_etapas.jsonl` (los segundos de `FIN_PROCESO_EMISION`) y con el evento `REEMISION_AUTORIZADA` en `romeral.sqlite3`.
