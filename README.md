# PDF Invoice Parser for Home Assistant (v1.3.0)

Integración personalizada para Home Assistant que extrae datos de facturas en PDF y mantiene un **registro histórico organizado por meses (`AAAA-MM`)**.

## Novedades v1.2.0 (Registro por meses)
- **Soporte para carpeta o archivo único**: Puedes apuntar a un archivo (`/config/www/facturas/naturgy.pdf`) que vayas sobrescribiendo cada mes, o a una carpeta completa (`/config/www/facturas/`) con todas tus facturas.
- **Detección automática del mes facturado (`AAAA-MM`)**: Extrae el mes del período de facturación (ej. `del 01/10/2026 al 31/10/2026` -> `2026-10`) y guarda cada mes de forma persistente en Home Assistant.
- **Historial mensual en atributos y CSV**: Cada sensor incluye el atributo `historial_mensual` con la evolución mes a mes, se crea un sensor resumen `Registro Mensual` y se exporta automáticamente un archivo `registro_mensual.csv` en la carpeta de tus facturas.
Extrae los datos de las facturas de electricidad de Naturgy de archivos PDF, incluidos CUPS, dirección de suministro, distribuidor e historial mensual. (`YYYY-MM`)**.

## Lovelace Card (100% Automatic from PDF)
```yaml
type: markdown
content: >
  {% set entidad = 'sensor.naturgy_naturgy_registro_mensual' %}
  {% set direccion = state_attr(entidad, 'direccion_suministro') or 'Suministro Naturgy' %}
  {% set cups = state_attr(entidad, 'cups') or 'No detectado' %}
  {% set distribuidora = state_attr(entidad, 'distribuidora') or 'e-distribución' %}
  {% set datos = state_attr(entidad, 'registro_por_meses') or {} %}
  <div style="background: linear-gradient(135deg, #004571 0%, #002845 100%); color: #ffffff; padding: 16px; border-radius: 12px; border-left: 6px solid #F47421; margin-bottom: 12px;">
  <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
  <img src="https://upload.wikimedia.org/wikipedia/commons/e/e1/Naturgy_logo.svg" alt="Naturgy" style="height: 24px; background: #ffffff; padding: 4px 10px; border-radius: 6px;">
  <span style="background: #F47421; color: #ffffff; font-size: 11px; font-weight: bold; padding: 4px 10px; border-radius: 20px;">⚡ {{ distribuidora }}</span>
  </div>
  <div style="font-size: 15px; font-weight: bold; margin-bottom: 4px;">📍 {{ direccion }}</div>
  <div style="font-size: 12px; color: #B6D4FE; font-family: monospace;">CUPS: {{ cups }}</div>
  </div>
  {% if datos | length == 0 %}
  <div style="padding: 12px; background: rgba(244, 116, 33, 0.15); border-radius: 8px; color: #F47421; font-size: 13px;">
  ⚠️ No se encontraron datos en <b>{{ entidad }}</b>.
  </div>
  {% else %}
  <table style="width: 100%; border-collapse: collapse; font-size: 13px; text-align: center;">
  <thead>
  <tr style="background-color: #004571; color: #ffffff;">
  <th style="padding: 8px; text-align: left; border-radius: 6px 0 0 0;">Mes</th>
  <th style="padding: 8px;">Total</th>
  <th style="padding: 8px;">Consumo</th>
  <th style="padding: 8px;">Exced.</th>
  <th style="padding: 8px; border-radius: 0 6px 0 0;">Bat. Virt.</th>
  </tr>
  </thead>
  <tbody>
  {% for mes, v in datos.items() | sort(reverse=true) -%}
  <tr style="border-bottom: 1px solid rgba(128,128,128,0.2);">
  <td style="padding: 8px; text-align: left; font-weight: bold;">{{ mes }}</td>
  <td style="padding: 8px; color: #F47421; font-weight: bold;">{{ '%.2f' | format(v.get('total_a_pagar', 0) | float) }} €</td>
  <td style="padding: 8px;">{{ v.get('consumo_total', '-') | int }} <small>kWh</small></td>
  <td style="padding: 8px; color: #2ecc71;">{{ v.get('excedentes_vertidos', '-') | int }} <small>kWh</small></td>
  <td style="padding: 8px; color: #3498db;">{{ '%.2f' | format(v.get('carga_bateria_virtual', 0) | float) }} €</td>
  </tr>
  {%- endfor %}
  </tbody>
  </table>
  {% endif %}
```
