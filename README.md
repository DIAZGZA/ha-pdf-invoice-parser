# PDF Invoice Parser for Home Assistant (v1.4.4)

Integración personalizada para Home Assistant (compatible con HACS) que extrae datos de facturas en PDF, detecta automáticamente el **CUPS**, la **dirección de suministro**, la **distribuidora** y el **período facturado (`AAAA-MM`)**, y mantiene un registro histórico mensual persistente y exportado a CSV.

## Novedades v1.4.4
- **Extracción automática de metadatos del suministro**: Lee el **CUPS**, la **dirección de suministro**, la **distribuidora** y la **tarifa** directamente del PDF.
- **Suite completa de tarjetas Lovelace en `lovelace/`**:
  1. `lovelace/tarjeta_naturgy.yaml`: Cabecera corporativa con logotipos SVG de **Naturgy** y **e-distribución** incrustados (100 % offline), dirección, CUPS y tabla histórica de importes, consumos, excedentes y Batería Virtual.
  2. `lovelace/tarjeta_tramos_horarios.yaml`: Desglose mensual por tramos horarios (**Punta**, **Llano** y **Valle**) con porcentajes y precio del kWh.
  3. `lovelace/grafica_consumo_vs_excedentes.yaml`: Gráfica comparativa mensual de **Consumo vs. Excedentes (kWh)** tanto nativa (sin instalar nada extra) como lista para `apexcharts-card`.

## Instalación mediante HACS
1. Sube este repositorio a tu cuenta de GitHub.
2. En Home Assistant, abre **HACS** -> **Integraciones** -> menú superior derecho -> **Repositorios personalizados**.
3. Añade la URL de tu repositorio con categoría **Integración**, descárgalo y reinicia Home Assistant.

## Configuración
1. Ve a **Ajustes** -> **Dispositivos y servicios** -> **Añadir integración** -> **PDF Invoice Parser**.
2. Selecciona **Naturgy Luz (14 sensores + Registro Mensual)**.
3. Indica el nombre del dispositivo y la carpeta donde almacenas tus facturas PDF (por ejemplo, `/config/www/facturas`).
