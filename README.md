# PDF Invoice Parser for Home Assistant (v1.2.0)

Integración personalizada para Home Assistant que extrae datos de facturas en PDF y mantiene un **registro histórico organizado por meses (`AAAA-MM`)**.

## Novedades v1.2.0 (Registro por meses)
- **Soporte para carpeta o archivo único**: Puedes apuntar a un archivo (`/config/www/facturas/naturgy.pdf`) que vayas sobrescribiendo cada mes, o a una carpeta completa (`/config/www/facturas/`) con todas tus facturas.
- **Detección automática del mes facturado (`AAAA-MM`)**: Extrae el mes del período de facturación (ej. `del 01/10/2026 al 31/10/2026` -> `2026-10`) y guarda cada mes de forma persistente en Home Assistant.
- **Historial mensual en atributos y CSV**: Cada sensor incluye el atributo `historial_mensual` con la evolución mes a mes, se crea un sensor resumen `Registro Mensual` y se exporta automáticamente un archivo `registro_mensual.csv` en la carpeta de tus facturas.

## Ejemplo de tarjeta Markdown en Lovelace (Tabla por meses)
```yaml
type: markdown
title: Histórico Facturas Naturgy
content: |
  | Mes | Total (€) | Consumo (kWh) | Excedentes (kWh) | Bat. Virtual (€) |
  | :--- | :---: | :---: | :---: | :---: |
  {% set datos = state_attr('sensor.naturgy_registro_mensual', 'registro_por_meses') or {} %}
  {% for mes, v in datos.items() | sort(reverse=true) %}
  | **{{ mes }}** | {{ v.get('total_a_pagar', '-') }} € | {{ v.get('consumo_total', '-') }} | {{ v.get('excedentes_vertidos', '-') }} | {{ v.get('carga_bateria_virtual', '-') }} € |
  {% endfor %}
```
