# PDF Invoice Parser for Home Assistant (v1.6.3)
Desarrollado por **@DIAZGZA**.

Integración personalizada para Home Assistant (compatible con HACS) que extrae datos de facturas en PDF (perfil automático para **Naturgy Luz** o modo **Regex personalizado**), detecta el CUPS, la dirección completa de suministro, la distribuidora, la tarifa y la fecha de fin de contrato, manteniendo un histórico mensual exportable a CSV.

## Características principales
* **Perfil Naturgy Luz (16 sensores + 1 interruptor):** Extrae importes, consumos por tramo horario, excedentes, Batería Virtual, precio kWh, CUPS, dirección multilínea, fecha de fin de contrato y días restantes.
* **Aviso de vencimiento configurable:** Incluye el interruptor `Aviso fin de contrato` para activar o desactivar recordatorios 30 días antes del vencimiento mediante notificaciones Push o Email.
* **Histórico y exportación CSV:** Guarda todos los meses (`AAAA-MM`) y genera automáticamente `registro_mensual_naturgy.csv`.
* **Tarjetas Lovelace incluidas:** 3 tarjetas listas para usar en la carpeta `lovelace/`.

## Instalación en Home Assistant (HACS)
1. Abre **HACS > Integraciones > menú superior derecho (tres puntos) > Repositorios personalizados**.
2. Añade `https://github.com/DIAZGZA/ha-pdf-invoice-parser` en la categoría **Integración**.
3. Descarga **PDF Invoice Parser** y reinicia Home Assistant.
4. Ve a **Ajustes > Dispositivos y servicios > Añadir integración**, busca **PDF Invoice Parser** y selecciona la carpeta donde guardas tus facturas PDF.

## Instalación de los logos y tarjetas Lovelace
1. **Logotipo de cabecera:** Guarda tu imagen PNG con los logotipos de comercializadora y distribuidora en `/config/www/lovelace.png` (se cargará automáticamente en Home Assistant como `/local/lovelace.png`).
2. **Tarjetas del panel:** Copia el contenido de los archivos de la carpeta `lovelace/` (`tarjeta_naturgy.yaml`, `tarjeta_tramos_horarios.yaml` y `grafica_consumo_vs_excedentes.yaml`) en tarjetas de tipo **Manual** de tu panel Lovelace, ajustando el nombre de la entidad (`entidad`) si fuera necesario.
