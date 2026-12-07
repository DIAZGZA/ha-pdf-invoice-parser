# PDF Invoice Parser for Home Assistant (v1.5.0)

Desarrollado por **[@DIAZGZA](https://github.com/DIAZGZA)**.

Integración personalizada para Home Assistant (compatible con **HACS**) que extrae automáticamente los datos clave de tus facturas en PDF (perfil dedicado para **Naturgy Luz** o modo **Regex personalizado**), detecta el **CUPS**, **dirección de suministro**, **distribuidora**, **tarifa** y **fecha de fin de contrato**, y mantiene un registro histórico organizado por meses (`AAAA-MM`) exportado a CSV.

---

## Características principales

* **Perfil Naturgy Luz (15 sensores + Registro Mensual):** Extrae importe total, consumo total, tramos horarios (*Punta*, *Llano*, *Valle*), excedentes vertidos, compensación de excedentes, carga en Batería Virtual, precio del kWh, días facturados, fecha de emisión, número de factura, **CUPS**, **dirección de suministro** y **fecha de fin de contrato**.
* **Modo Personalizado (Regex):** Permite extraer cualquier valor numérico o de texto de facturas de otras compañías mediante expresiones regulares con grupo de captura `(...)`.
* **Histórico mensual y exportación a CSV:** Escanea una carpeta completa o un archivo único, almacena cada mes de forma persistente y genera `registro_mensual_naturgy.csv` en la carpeta de facturas.
* **Suite de tarjetas Lovelace:** Incluye 3 tarjetas listas para usar en la carpeta `lovelace/`.

---

## Instalación mediante HACS

1. Abre **HACS** en Home Assistant y entra en **Integraciones**.
2. Pulsa el menú de tres puntos (arriba a la derecha) → **Repositorios personalizados**.
3. Añade la URL `https://github.com/DIAZGZA/ha-pdf-invoice-parser` y selecciona la categoría **Integración**.
4. Descarga **PDF Invoice Parser** y reinicia Home Assistant.

## Configuración de la integración

1. Ve a **Ajustes** → **Dispositivos y servicios** → **Añadir integración**.
2. Busca **PDF Invoice Parser**.
3. Elige **Naturgy Luz** (o *Personalizado*), indica el nombre del dispositivo (ej. `Naturgy`) y la ruta local donde guardas tus facturas PDF (ej. `/config/www/facturas`).

---

## Guía de instalación de las tarjetas Lovelace y logotipos

En la carpeta `lovelace/` del repositorio encontrarás tres plantillas listas para tu panel de control:

* `lovelace/tarjeta_naturgy.yaml`: Tarjeta principal con cabecera corporativa, logotipo, dirección, CUPS, tarifa, **fecha de fin de contrato** y tabla histórica mensual.
* `lovelace/tarjeta_tramos_horarios.yaml`: Desglose mensual por tramos **Punta**, **Llano** y **Valle** con porcentajes y precio del kWh.
* `lovelace/grafica_consumo_vs_excedentes.yaml`: Comparativa visual mensual de **Consumo vs. Excedentes (kWh)**.

### 1. Cómo añadir los logotipos en Home Assistant (`/local/lovelace.png`)
La tarjeta principal (`tarjeta_naturgy.yaml`) carga el logotipo desde la ruta `/local/lovelace.png`, que corresponde a la carpeta pública `/config/www/` (o `/homeassistant/www/`) de tu servidor:

1. Guarda tu imagen PNG con los logotipos de comercializadora y distribuidora en `/config/www/lovelace.png` (se recomienda formato **PNG-32** con fondo transparente o pastilla blanca redondeada y resolución aproximada de **280 × 72 px** a **400 × 100 px**).
2. Puedes subir el archivo fácilmente usando los complementos **File Editor**, **Studio Code Server** o mediante **Samba**.
3. Si reemplazas la imagen, recarga el navegador con `Ctrl + F5` (o vacía la caché de la app móvil) para ver el cambio al instante.

### 2. Cómo añadir las tarjetas a tu panel (Dashboard)
1. En tu panel de Home Assistant, pulsa el icono del lápiz (**Editar panel**) en la esquina superior derecha.
2. Haz clic en **+ Añadir tarjeta** y baja hasta seleccionar **Manual** (al final de la lista).
3. Copia y pega el contenido YAML del archivo deseado (`tarjeta_naturgy.yaml`, `tarjeta_tramos_horarios.yaml` o `grafica_consumo_vs_excedentes.yaml`).
4. Asegúrate de que la primera línea `{% set entidad = '...' %}` coincide con el ID real de tu sensor resumen (puedes comprobarlo en **Herramientas para desarrolladores → Estados** buscando `_registro_mensual`, por ejemplo `sensor.naturgy_naturgy_registro_mensual`).
5. Pulsa **Guardar**.
