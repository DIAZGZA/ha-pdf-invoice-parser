DOMAIN = "pdf_invoice_parser"
CONF_MODE = "mode"
MODE_NATURGY = "naturgy"
MODE_CUSTOM = "custom"

CONF_FILE_PATH = "file_path"
CONF_REGEX = "regex"
CONF_UNIT = "unit_of_measurement"
CONF_NAME = "name"
CONF_SENSORS = "sensors"
DEFAULT_SCAN_INTERVAL_MINUTES = 15

NATURGY_SENSORS = [
    {
        "key": "total_pagar",
        "name": "Total a pagar",
        "regex": r"Total a pagar\s+(-?[0-9.,]+)\s*€",
        "unit_of_measurement": "EUR",
        "icon": "mdi:currency-eur",
    },
    {
        "key": "consumo_total",
        "name": "Consumo total",
        "regex": r"Total consumo\s+([0-9.,]+)\s*kWh",
        "unit_of_measurement": "kWh",
        "icon": "mdi:lightning-bolt",
    },
    {
        "key": "consumo_punta",
        "name": "Consumo Punta",
        "regex": r"Punta real\s+[0-9.]+\s+([0-9.,]+)\s*kWh",
        "unit_of_measurement": "kWh",
        "icon": "mdi:flash-alert",
    },
    {
        "key": "consumo_llano",
        "name": "Consumo Llano",
        "regex": r"Llano real\s+[0-9.]+\s+([0-9.,]+)\s*kWh",
        "unit_of_measurement": "kWh",
        "icon": "mdi:flash",
    },
    {
        "key": "consumo_valle",
        "name": "Consumo Valle",
        "regex": r"Valle real\s+[0-9.]+\s+([0-9.,]+)\s*kWh",
        "unit_of_measurement": "kWh",
        "icon": "mdi:flash-outline",
    },
    {
        "key": "excedentes_kwh",
        "name": "Excedentes vertidos",
        "regex": r"Valoración excedentes\s+-?([0-9.,]+)\s*kWh",
        "unit_of_measurement": "kWh",
        "icon": "mdi:solar-power",
    },
    {
        "key": "compensacion_excedentes",
        "name": "Compensación excedentes",
        "regex": r"Subtotal Compensación Excedentes\s+(-?[0-9.,]+)\s*€",
        "unit_of_measurement": "EUR",
        "icon": "mdi:solar-power-variant",
    },
    {
        "key": "bateria_virtual",
        "name": "Carga Batería Virtual",
        "regex": r"Importe a cargar en la Batería Virtual\s+(-?[0-9.,]+)\s*€",
        "unit_of_measurement": "EUR",
        "icon": "mdi:battery-charging",
    },
    {
        "key": "precio_kwh",
        "name": "Precio kWh energía",
        "regex": r"Consumo electricidad\s+[0-9.,]+\s*kWh\s*x\s*([0-9.,]+)\s*€/kWh",
        "unit_of_measurement": "EUR/kWh",
        "icon": "mdi:tag-outline",
    },
    {
        "key": "dias_facturados",
        "name": "Días facturados",
        "regex": r"Contrato:\s*[0-9]+\s+([0-9]+)\s*días",
        "unit_of_measurement": "d",
        "icon": "mdi:calendar-range",
    },
    {
        "key": "fecha_emision",
        "name": "Fecha emisión",
        "regex": r"Fecha de emisión:\s*([0-9]{2}/[0-9]{2}/[0-9]{4})",
        "unit_of_measurement": None,
        "icon": "mdi:calendar",
    },
    {
        "key": "numero_factura",
        "name": "Número de factura",
        "regex": r"N\.º de factura:\s*([A-Z0-9]+)",
        "unit_of_measurement": None,
        "icon": "mdi:file-document-outline",
    },
]
