# PDF Invoice Parser for Home Assistant

Integración personalizada para Home Assistant que extrae datos de facturas en formato PDF y los expone como sensores. Incluye un **perfil preconfigurado para facturas de Naturgy (Luz + Autoconsumo/Batería Virtual)** que crea los 12 sensores principales de una sola vez, además de un modo personalizado con expresiones regulares (`regex`).

## Instalación mediante HACS
1. Abre **HACS** en Home Assistant.
2. Ve a **Integraciones** -> menú de tres puntos arriba a la derecha -> **Repositorios personalizados**.
3. Añade la URL de este repositorio y selecciona la categoría **Integración**.
4. Descarga **PDF Invoice Parser** y reinicia Home Assistant.

## Configuración
1. Ve a **Ajustes** -> **Dispositivos y servicios** -> **Añadir integración**.
2. Busca **PDF Invoice Parser**.
3. Elige entre:
   - **Perfil Naturgy (automático)**: solo indica el nombre del dispositivo y la ruta del archivo PDF (ej. `/config/www/facturas/naturgy.pdf`) para generar automáticamente los sensores de importe, consumos (punta, llano, valle, total), excedentes, batería virtual, precio kWh, días, fecha y número de factura.
   - **Sensor personalizado (Regex)**: define tu propio patrón `regex` con un grupo de captura `(...)` para cualquier otra compañía.

## Actualización bajo demanda
Puedes llamar al servicio `homeassistant.update_entity` desde cualquier automatización (por ejemplo, tras descargar la factura por correo o carpeta) para refrescar los valores al instante.
