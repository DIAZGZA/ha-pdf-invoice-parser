# PDF Invoice Parser for Home Assistant (v1.4.0)

Integración personalizada para Home Assistant que extrae datos de facturas en formato PDF (importes, consumos, excedentes, batería virtual, CUPS, dirección de suministro y tarifa) y mantiene un registro histórico organizado por meses (`AAAA-MM`).

## Novedades en v1.4.0
- **Extracción automática de metadatos del suministro**: Detecta el **CUPS**, la **Dirección de suministro**, la **Distribuidora** y la **Tarifa** directamente del texto de la factura PDF.
- **Atributos listos para Lovelace**: Expone `cups`, `direccion_suministro`, `distribuidora` y `tarifa` directamente en `sensor.<nombre>_registro_mensual`.
- **Soporte multi-archivo**: Lee todos los PDF de una carpeta (ej. `/config/www/facturas/`) y los ordena cronológicamente.
