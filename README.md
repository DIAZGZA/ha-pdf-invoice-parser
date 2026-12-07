# PDF Invoice Parser for Home Assistant (v1.6.0)
Desarrollado por [@DIAZGZA](https://github.com/DIAZGZA).

Integración personalizada para **Home Assistant** (compatible con **HACS**) que analiza facturas en PDF (con perfil automático para **Naturgy Luz** o modo **Regex personalizado**), detecta CUPS, dirección de suministro, distribuidora, tarifa, fecha de fin de contrato y mantiene un histórico mensual con exportación automática a CSV.

---

## ✨ Novedades y Características Principales

* **Perfil Naturgy Luz (16 sensores + Resumen Mensual):**
  * Extrae automáticamente: *Total a pagar*, *Consumo total*, *Punta*, *Llano*, *Valle*, *Excedentes vertidos*, *Compensación excedentes*, *Carga Batería Virtual*, *Precio kWh*, *Días facturados*, *Fecha emisión*, *Número de factura*, *CUPS*, *Dirección de suministro*, *Fin de contrato* y *Días hasta fin de contrato*.
  * Genera el sensor resumen **`Registro Mensual`** con todo el histórico organizado por meses (`AAAA-MM`) y exporta un fichero `registro_mensual_naturgy.csv` en la misma carpeta de facturas.
* **Recordatorio Configurable de Fin de Contrato (`v1.6.0`):**
  * Incluye el interruptor **`Aviso fin de contrato`** (`switch.<nombre>_aviso_fin_de_contrato`) para activar o desactivar las alertas cuando el cliente lo desee.
  * Cuando faltan **30 días o menos** para la fecha de vencimiento del contrato y el interruptor está encendido, genera una notificación persistente en Home Assistant y dispara el evento `pdf_invoice_parser_contract_expiring` para enviar avisos **Push al móvil** o **Email**.
* **Modo Personalizado (Regex):** Extrae cualquier dato numérico o de texto de cualquier factura PDF.

---

## 🚀 Instalación Rápida (HACS)

1. Abre **HACS** en Home Assistant > **Integraciones** > menú superior derecho (tres puntos) > **Repositorios personalizados**.
2. Añade la URL `https://github.com/DIAZGZA/ha-pdf-invoice-parser` en la categoría **Integración**.
3. Descarga **PDF Invoice Parser** y **reinicia Home Assistant**.
4. Ve a **Ajustes > Dispositivos y servicios > Añadir integración**, busca **PDF Invoice Parser** y selecciona el perfil deseado junto con la ruta de tus facturas (ej. `/config/www/facturas`).

---

## 🎨 Guía de Instalación de Tarjetas Lovelace y Logotipos

En la carpeta `lovelace/` encontrarás tres tarjetas listas para copiar y pegar:
* `lovelace/tarjeta_naturgy.yaml`: Cabecera con logotipo, dirección, CUPS, tarifa, fecha de fin de contrato y tabla histórica mensual.
* `lovelace/tarjeta_tramos_horarios.yaml`: Desglose mensual por tramos Punta, Llano y Valle con porcentajes.
* `lovelace/grafica_consumo_vs_excedentes.yaml`: Comparativa visual mensual de consumo frente a excedentes.

### Pasos para configurarlas:
1. **Colocar el logotipo local:** Guarda tu imagen de logotipo en `/config/www/lovelace.png` (Home Assistant la cargará automáticamente mediante la ruta `/local/lovelace.png`). Si acabas de subirla, recarga el navegador con **`Ctrl + F5`**.
2. **Añadir las tarjetas al panel:**
   * En tu panel de Home Assistant, pulsa **Editar panel** (icono del lápiz) > **Añadir tarjeta** > baja hasta el final y elige **Manual**.
   * Pega el contenido del archivo YAML correspondiente y ajusta la primera línea `{% set entidad = '...' %}` si tu sensor tiene otro nombre (puedes verlo en *Herramientas para desarrolladores > Estados*).

---

## 🔔 Automatización para Push al Móvil o Email

En la carpeta `automations/aviso_fin_contrato.yaml` tienes una automatización lista para importar en **Ajustes > Automatizaciones y escenas > Crear automatización > Editar en YAML**. Permite recibir un aviso en tu móvil o correo electrónico 1 mes antes de que venza el contrato y controlarlo directamente desde el interruptor **`Aviso fin de contrato`** de tu dispositivo.
