DOMAIN = "pdf_invoice_parser"
CONF_MODE = "mode"
MODE_NATURGY = "naturgy_luz"
MODE_CUSTOM = "custom"

CONF_FILE_PATH = "file_path"
CONF_REGEX = "regex"
CONF_UNIT = "unit_of_measurement"
CONF_NAME = "name"
DEFAULT_SCAN_INTERVAL_MINUTES = 15

ATTR_REMINDER_ENABLED = "reminder_enabled"
EVENT_CONTRACT_EXPIRING = "pdf_invoice_parser_contract_expiring"
REMINDER_DAYS_THRESHOLD = 30

NATURGY_SENSORS = [
    {
        "key": "total_a_pagar",
        "name": "Total a pagar",
        "regex": r"Total a pagar\s+(-?[0-9.,]+)\s*€",
        "unit": "EUR",
        "icon": "mdi:currency-eur",
    },
    {
        "key": "consumo_total",
        "name": "Consumo total",
        "regex": r"Total consumo\s+([0-9.,]+)\s*kWh",
        "unit": "kWh",
        "icon": "mdi:flash",
    },
    {
        "key": "consumo_punta",
        "name": "Consumo Punta",
        "regex": r"Punta real\s+[0-9.]+\s+([0-9.,]+)\s*kWh",
        "unit": "kWh",
        "icon": "mdi:flash-alert",
    },
    {
        "key": "consumo_llano",
        "name": "Consumo Llano",
        "regex": r"Llano real\s+[0-9.]+\s+([0-9.,]+)\s*kWh",
        "unit": "kWh",
        "icon": "mdi:flash-outline",
    },
    {
        "key": "consumo_valle",
        "name": "Consumo Valle",
        "regex": r"Valle real\s+[0-9.]+\s+([0-9.,]+)\s*kWh",
        "unit": "kWh",
        "icon": "mdi:weather-night",
    },
    {
        "key": "excedentes_vertidos",
        "name": "Excedentes vertidos",
        "regex": r"Valoración excedentes\s+-?([0-9.,]+)\s*kWh",
        "unit": "kWh",
        "icon": "mdi:solar-power",
    },
    {
        "key": "compensacion_excedentes",
        "name": "Compensación excedentes",
        "regex": r"Subtotal Compensación Excedentes\s+(-?[0-9.,]+)\s*€",
        "unit": "EUR",
        "icon": "mdi:cash-refund",
    },
    {
        "key": "carga_bateria_virtual",
        "name": "Carga Batería Virtual",
        "regex": r"Importe a cargar en la Batería Virtual\s+(-?[0-9.,]+)\s*€",
        "unit": "EUR",
        "icon": "mdi:battery-charging",
    },
        {
        "key": "descuento_bateria_virtual",
        "name": "Uso Batería Virtual",
        "regex": r"Uso\s+Bater[íi]a\s+Virtual\s+(-?[0-9.,]+)\s*€",
        "unit": "EUR",
        "icon": "mdi:battery-minus",
    },
    {
        "key": "precio_kwh",
        "name": "Precio kWh energía",
        "regex": r"Consumo electricidad\s+[0-9.,]+\s*kWh\s*x\s*([0-9.,]+)\s*€/kWh",
        "unit": "EUR/kWh",
        "icon": "mdi:tag-outline",
    },
    {
        "key": "dias_facturados",
        "name": "Días facturados",
        "regex": r"Contrato:\s*[0-9]+\s+([0-9]+)\s*días",
        "unit": "d",
        "icon": "mdi:calendar-range",
    },
    {
        "key": "fecha_emision",
        "name": "Fecha emisión",
        "regex": r"Fecha de emisión:\s*([0-9]{2}/[0-9]{2}/[0-9]{4})",
        "unit": None,
        "icon": "mdi:calendar",
    },
    {
        "key": "numero_factura",
        "name": "Número de factura",
        "regex": r"N\.º de factura:\s*([A-Z0-9]+)",
        "unit": None,
        "icon": "mdi:file-document-outline",
    },
    {
        "key": "cups",
        "name": "CUPS",
        "regex": r"(?:C[óo]digo\s+(?:unificado\s+de\s+punto\s+de\s+suministro\s*\()?CUPS\)?)[:\s]+([A-Z0-9]{20,22})",
        "unit": None,
        "icon": "mdi:identifier",
    },
    {
        "key": "direccion_suministro",
        "name": "Dirección suministro",
        "regex": r"Direcci[óo]n de suministro[:\s]+([\s\S]+?)(?=\nN\.º de factura:)",
        "unit": None,
        "icon": "mdi:map-marker",
    },
    {
        "key": "fin_contrato",
        "name": "Fin de contrato",
        "regex": r"(?:Fecha\s+(?:de\s+)?)?[Ff]in(?:al)?\s+(?:de(?:l)?\s+)?contrato[:\s]+([0-9]{2}/[0-9]{2}/[0-9]{4})",
        "unit": None,
        "icon": "mdi:calendar-clock",
    },
]
