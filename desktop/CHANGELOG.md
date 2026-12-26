# Historial de cambios

Reconstruido a partir de las notas de versión que vivían como archivos `LEER_PRIMERO_*`/`LEEME*` y que hoy están en `legacy/release_notes/`. Formato basado en [Keep a Changelog](https://keepachangelog.com/), versiones en orden descendente.

Numeración desde la v2.10.24: cada cambio chico que se instala en el PC del acceso sube el último número (2.10.24, 2.10.25...); un cambio grande sube el segundo (2.11.0). Cada versión instalada tiene aquí su entrada con lo que trae, y el título de la ventana muestra el mismo número.

Antecedente: la v1.18 (no cubierta aquí) agregó un historial de cierres de caja con clave de supervisor, sin tocar emisión tributaria.

## [v2.10.25] - 2026-12-26
Aviso al escanear una entrada online que no sirve ese día (cambio del repositorio, no de Rodrigo).

- Al buscar una entrada vigente que hoy no sirve (la general el 1 de enero, o la "Entrada 1 de enero" cualquier otro día), la ventana de canje muestra "NO SIRVE HOY" en rojo con el motivo y deja bloqueado el botón CANJEAR Y EMITIR BOLETA. Antes decía "ENTRADA VÁLIDA" en verde y el motivo aparecía recién al apretar el botón.
- Sin cambios en ventas presenciales, emisión, impresión ni cierre de caja.

## [v2.10.24] - 2026-12-15
Destrabar la caja cuando un envío DTE 39 queda sin resultado (cambio del repositorio, no de Rodrigo).

- En Opciones > Control DTE hay dos botones nuevos, ambos con clave de supervisor y respaldo de la base antes de cambiar nada:
  - **REEMITIR BOLETA**: solo para ventas de hoy con el envío en ENVIO_INICIADO o INCIERTO. Avisa que hay que revisar el portal antes, porque si el envío anterior sí llegó se emite una segunda boleta real, y muestra el folio si la respuesta guardada de Facturacion.cl lo trae. El intento anterior queda descrito en `eventos_dte`.
  - **ANULAR VENTA**: pide un motivo y marca la venta `ANULADA`. No cuenta en el cierre de caja, no se puede emitir y deja de bloquear la caja; se conserva en el historial. No acepta ventas con folio: una boleta emitida se anula con nota de crédito en el portal.
- La columna "Revisión" de Control DTE muestra "ENVÍO INCIERTO · bloquea caja" en vez de "Pendiente, no transmitida" para esas ventas, y el encabezado dice qué venta bloquea la caja.
- El aviso "DTE pendiente de conciliación" indica dónde resolverlo.

## [v2.10.23]
Grupos especiales pasa a color amarillo con texto negro; al seleccionarlo se oscurece y muestra una marca de selección. Sin cambios en la lógica de ventas, emisión, impresión ni QR.

Cambios de esta integración en el repositorio (no vienen de Rodrigo):
- La boleta térmica dice "1 persona x" en singular cuando la cantidad es 1 (Rodrigo escribe "1 personas x").
- La búsqueda de impresoras con PowerShell se ejecuta sin ventana de consola (`CREATE_NO_WINDOW`), para que no aparezca una ventana negra en el `.exe`.
- La precarga de la impresora de la v2.10.20 leía la configuración desde el hilo secundario, y SQLite lo rechaza, por lo que en la versión de Rodrigo la optimización nunca llegaba a ejecutarse. Aquí la configuración se lee primero en el hilo principal.
- La lista de impresoras de Windows se conserva toda la jornada (antes 60 s) y se vuelve a pedir solo cuando la impresora configurada no aparece o SumatraPDF falla, para no esperar a PowerShell en cada venta.
- Al abrir la app se precargan en segundo plano la búsqueda de impresoras y PyMuPDF, numpy y Pillow (sin imprimir nada ni abrir documentos), para que la primera venta no espere.
- Decisión del 2-12-2026 (Rodrigo y Nico), temporal: el cierre de caja no pide la clave de supervisor; el historial de cierres sí. La clave vuelve con los roles reales en la Fase 3. El encabezado de la ventana de cierre ya no dice "Supervisor".
- La recuperación del PDF oficial espera 1,3 segundos antes de la primera consulta: en los registros de tiempos la consulta inmediata falló 191 de 192 veces y cada consulta cuesta cerca de 0,8 s, y el PDF solía llegar en la segunda consulta antigua, unos 1,33 s después de emitir.
- Se restauran `Configurar_Impresora_Windows.py` y `ACTIVAR_VENTAS_AUTOMATICAS.py`, que los `.bat` llamaban pero nunca se habían copiado a esta carpeta (copias exactas de la v2.10.23 de Rodrigo).
- Si un día anterior quedó con ventas sin cierre, la app lo avisa al abrirse ("CIERRE OBLIGATORIO", con la fecha) y de nuevo en cada intento de venta o canje bloqueado; antes el aviso salía una sola vez por fecha y los intentos siguientes se bloqueaban sin explicación.
- Al canjear una entrada online ya no aparece el mensaje que había que cerrar con OK: la ventana "Canje de entrada online" muestra "CANJE LISTO", luego "BOLETA IMPRESA" con el folio y se cierra sola para volver a la pantalla principal. Si la boleta no se emite o no se imprime, la ventana queda abierta con "REVISAR" y el mismo aviso de siempre.

## [v2.10.22]
Correcciones operativas. Nueva modalidad Grupos especiales, con tarifa unitaria libre y positiva que se reinicia tras cada venta, y reportes por servicio. Cabañas y Camping mantienen el ingreso de tarifa unitaria. La boleta térmica muestra cantidad x tarifa para los tres servicios, con "promedio aprox." si un registro antiguo no divide exacto. El cierre de caja deja de pedir clave, y se conservan la confirmación definitiva y el bloqueo por jornadas pendientes. El DTE oficial mantiene una sola unidad de servicio y el total; no cambia el protocolo SOAP.

## [v2.10.21]
REGISTRAR VENTA se mueve junto al Total a pagar, arriba a la derecha, lejos de la barra de tareas de Windows. Misma acción y validaciones; se conservan las optimizaciones de impresión de la v2.10.20.

## [v2.10.20]
Optimización conservadora de latencia: durante la emisión SOAP se prepara en paralelo la lista de impresoras de Windows y se verifica la ruta de SumatraPDF, para no esperar la enumeración con PowerShell al enviar a la cola. No cambia emisión, folios, reintentos, conciliación, cierre obligatorio, formato PDF417 ni la comprobación de la cola de impresión.

## [v2.10.19]
Medición desglosada de la latencia de recuperación del PDF y nuevo reporte de las últimas 10 ventas. Sin cambios en emisión, folios, bloqueos de seguridad ni formato térmico.

## [v2.10.18]
La recuperación del PDF oficial reutiliza la misma sesión HTTPS para `ObtenerLink` y la descarga, en vez de abrir una segunda sesión. Optimización de conexión, sin cambios tributarios.

## [v2.10.17]
Esperas iniciales entre consultas del PDF acortadas (de 1,1,2 segundos a 0.5,0.75,1.5 segundos). No cambia emisión SOAP, control de duplicados, folios ni impresión térmica.

## [v2.10.16]
Cachea la lista de impresoras de Windows por 60 segundos en vez de invocar PowerShell en cada boleta. Agrega `REPORTE_RENDIMIENTO_Windows.bat` para revisar diagnósticos locales.

## [v2.10.15.1]
Identificación visual de la versión en el título y el encabezado de la aplicación. No toca emisión, impresión ni conciliación.

## [v2.10.15]
Cache del WSDL y herramienta de conciliación local segura (`REVISAR_CONCILIACION_SIN_EMITIR_Windows.bat`) para corregir solo el registro de intentos SOAP cuando la venta y el control ya coinciden en folio con el XML local.

## [v2.10.14]
Caja con emisión e impresión automáticas de DTE 39. La activación (`ACTIVAR_VENTAS_AUTOMATICAS_Windows.bat`) es una decisión explícita en el PC de caja, no ocurre al descomprimir.

## [v2.10.13]
Formato térmico de 80 mm aprobado: `impresion_oficial.py` usa `boleta_termica_romeral.py` para extraer el timbre PDF417 de una venta ya emitida, sin modificar el PDF oficial.

## [v2.10.11]
Primera emisión real autorizada: una boleta de $12.000 (Efectivo, 1 Entrada General), ejecutada una sola vez con `EMISION_UNICA_REAL_12000_Windows.bat`.

## [v2.10.10]
Corrección de Cabañas y Camping: el valor por persona se multiplica por la cantidad. La emisión real seguía sin habilitarse automáticamente.

## [v2.10.9]
Corrección del monto total en Cabañas y Camping: el monto ingresado ya no se multiplica por la cantidad de personas; se guarda como total real.

## [v2.10.8]
Control preventivo de caja: registrar una venta exige que el ambiente sea producción y que `emision_habilitada` esté en `true` antes de guardarla.

## [v2.10.7]
`Auditoria_PreEmision_SOLO_LECTURA.bat`: revisión local de dependencias, credenciales, configuración y operaciones pendientes, sin conectarse a Facturacion.com.

## [v2.10.6]
`Verificar_Autenticacion_Produccion_SOLO_LECTURA.bat`: verificación de solo lectura contra una boleta DTE 39 ya existente (folio 26185), sin invocar `Procesar`.

## [v2.10.5]
`EMISION_REAL_CONTROLADA.py` exige el booleano `emision_habilitada=true` antes de cualquier reserva o llamada SOAP. El panel de estado de producción se aclara como solo lectura.

## [v2.10.4]
Revisión conservadora del flujo de impresión automática para usar una copia a 80 mm del PDF oficial completo, sin reconstruir datos tributarios. Corrección de nomenclatura del evento de impresión en Windows.

## [v2.10.3]
Prueba de impresión local de 80 mm con un PDF rotulado "muestra no tributaria", sin emitir ni consultar ningún DTE.

## [v2.10.2]
Ambiente de pruebas PLANO con las cuatro modalidades (Entrada General, Piscina Temperada, Cabañas, Camping) y medio de pago, con vista previa antes de enviar.

## [v2.10.1]
Prueba integrada PLANO: vista previa del TXT antes de enviar, con registro automático de folio cuando el XML confirma éxito.

## [v2.10.0]
Etapa 1: simulador aislado de conciliación PLANO, sin llamadas SOAP reales ni efecto sobre la caja o credenciales de producción.

## [v2.9.9]
Prueba manual aislada de DTE 39 PLANO: permite ver el TXT antes de enviar y, solo con autorización explícita, un único intento de `Procesar` con RUT de prueba.

## [v2.9.8]
Diagnóstico de solo lectura del CAF en ambiente PLANO, usando credenciales de prueba guardadas aparte de las de producción.

## [v2.9.7]
Configuración de credenciales PLANO (pruebas) en Opciones, protegida por clave de supervisor; la clave se guarda en el llavero del sistema, nunca junto a las credenciales de producción.

## [v2.9.6]
Windows 1024x768: reconoce variantes de texto de "NO VENCE" en la respuesta de vigencia del CAF; si no la reconoce, informa un patrón anónimo en vez de arriesgar una interpretación incorrecta.

## [v2.9.5]
Windows 1024x768: reconoce el texto "NO VENCE" en el campo de vencimiento del proveedor sin interpretarlo como autorización de emisión. La emisión real permanece bloqueada.

## [v2.9.4]
Windows 1024x768: reconocimiento conservador de varios formatos de fecha para la vigencia del CAF, sin revelar el valor cuando el formato no se interpreta.

## [v2.9.3]
Windows: diagnóstico del CAF que reconoce los campos `RangoDesde`/`RangoHasta` además de `FolioDesde`/`FolioHasta`, sin certificar autenticación ni saldo utilizable.

## [v2.9.2]
Diseño compacto de la pantalla principal para la pantalla táctil Windows de 1024x768 (encabezado, modalidades en dos columnas, teclado numérico adaptable).

## [v2.9.1]
Primera versión candidata de pruebas en Windows (sin certificar en hardware real), con instalación mediante `INSTALAR_WINDOWS.bat` y `SumatraPDF` para impresión.

## [v2.9.0]
Preintegración del módulo QR online: botón "Ventas Online QR", lectura con pistola USB o manual, y registro de la huella SHA-256 del código sin llamadas externas ni validación de pago o fecha.

## [v2.8.1]
Cierre diario obligatorio: un cierre por fecha, protegido por clave de supervisor, con copia inmutable de las operaciones y bloqueo de ventas si quedan jornadas sin cerrar.

## [v2.8.0]
Candidata de pruebas con interfaz táctil corregida: botones redondeados, barra superior compacta, estado del CAF DTE 39 siempre visible y opción informativa de solicitar nuevos folios.

## [v2.7.9]
Corrección del lector de CAF DTE 39 para admitir ambos pares de campos de rango en la respuesta de `ConsultarCAF`.

## [v2.7.8]
Diagnóstico seguro de la consulta CAF: registra la estructura de la respuesta cuando no puede interpretarla, sin confirmar todavía el saldo de folios.

## [v2.7.7]
Monitor de folios CAF DTE 39: consulta de solo lectura en segundo plano al iniciar y cada 15 minutos, con estimación de saldo (no una certificación).

## [v2.7.6]
Control conservador de folios DTE 39: botón protegido por clave de supervisor con alerta cuando el proveedor informa explícitamente falta de folios.

## [v2.7.5] / [v2.7.4]
Ajustes visuales de la interfaz de caja (contraste de campos y medios de pago, reloj visible, formato de montos), sin tocar la integración tributaria.

## [v2.7.3]
Cabañas y Camping pasan a cantidad de personas por valor libre por persona, con el precio unitario y el total guardados por separado.

## [v2.7.2]
Confirmación de impresión sin ventana modal: la barra de estado muestra el folio y deja la pantalla libre.

## [v2.7.1]
Diagnóstico de tiempos: registra la duración de emisión, recuperación del PDF, generación térmica y envío a la cola de impresión en `romeral_diagnostico_etapas.jsonl`.

## [v2.7.0]
Sondeo más rápido del PDF oficial tras la emisión, con esperas crecientes (1,1,2,2,3,4,5,6,8 segundos) y medición de tiempos en `romeral_tiempos_impresion.jsonl`.

## [v2.6.9]
Impresión automática que espera el PDF oficial con hasta 7 consultas de solo lectura espaciadas en unos 40 segundos, e imprime una sola vez.

## [v2.6.8]
Reimpresión por folio oficial: permite reimprimir una boleta ya emitida ingresando su número de folio, con verificación de los datos antes de confirmar.

## [v2.6.7]
Representación térmica compacta para la impresora POS-80: una copia de presentación del PDF oficial, que nunca se modifica, con el timbre PDF417 extraído del original.

## [v2.6.6]
Corrección de la detección de la impresora CUPS en macOS cuando el sistema está en español (reconoce "la impresora" además de "printer").

## [v2.6.5]
Primera versión candidata de impresión térmica de 80 mm: genera una copia escalada del PDF oficial y busca explícitamente la impresora POS-80/3nStar.

## [v2.6.4]
Corrección de una lectura de configuración de impresora desde un hilo secundario: ahora se lee en el hilo principal de Tkinter antes de iniciar el trabajo en segundo plano.

## [v2.6.3]
Corrección del enlace al PDF oficial: decodifica la URL en Base64 que entrega `ObtenerLink`, verifica que pertenezca a `facturacion.cl` y fuerza HTTPS antes de descargar.

## [v2.6.2]
Diagnóstico del rechazo de `ObtenerLink`: guarda el mensaje de respuesta (parcialmente oculto) para revisión, sin modificar credenciales, ventas, folios ni cierres.

## [v2.6.1]
Revisión de la respuesta SOAP: admite un documento PLANO dentro de un sobre SOAP único y exige confirmación explícita por documento y folio antes de considerar éxito.

## [v2.6.0]
Primera candidata de impresión automática, sin validar en equipo real: intenta obtener el PDF oficial tras una emisión confirmada y enviarlo a la cola de impresión.

## [v2.5]
Historial de ingresos con fecha y hora de registro por separado de la fecha de emisión, y envío directo del PDF oficial a la cola de impresión.

## [v2.4]
Registro y emisión de DTE 39 automáticos al presionar Registrar Venta, con una sola transmisión real a Facturacion.com por venta.

## [v2.3.1]
Corrección del aviso "Conciliar con proveedor" cuando ya existen registros concordantes de confirmación SOAP, control de emisión y folio.

## [v2.3]
Integración de caja y emisión de DTE 39: botón Emitir DTE, emisión real con confirmación individual y un único envío por venta, con bloqueo ante timeout o resultado ambiguo.

## [v2.2]
Conciliación local segura: nuevos estados locales y bitácora de conciliación, sin conectarse todavía a respuestas reales del proveedor. Incluyó además una corrección del generador del TXT DTE 39 (se eliminó una etiqueta no documentada) y el primer intérprete de respuestas SOAP sin llamar al proveedor.

## [v2.1]
Registro DTE integrado sin emisión real: cada venta confirmada se registra atómicamente en una tabla de control de emisión, sin modificar ventas antiguas ni invocar `Procesar`.

## [v2.0 RC1]
Candidato a versión final que consolida la v1.18, sin nuevas funciones ni emisión electrónica. Incluyó un prototipo aislado de preemisión (`CONTROL_PREEMISION.py`) no integrado al flujo de ventas.
