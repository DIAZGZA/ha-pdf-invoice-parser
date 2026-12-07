# PDF Invoice Parser for Home Assistant (v1.4.4)
Desarrollado por @DIAZGZA.

Integración para Home Assistant (compatible con HACS) que extrae datos de facturas en PDF (perfil automático para **Naturgy Luz** o modo **Regex personalizado**), detecta el CUPS, dirección, distribuidora, período facturado y mantiene un histórico mensual en CSV.

## Características principales
* **Perfil Naturgy Luz:** Genera 14 sensores detallados y el sensor resumen `Registro Mensual`.
* **Modo Personalizado (Regex):** Extracción de datos mediante expresiones regulares.
* **Histórico y CSV:** Almacena los registros por mes (`AAAA-MM`) en un archivo CSV.
* **Tarjetas Lovelace:** Incluye 3 tarjetas con gráficos y logotipos SVG en la carpeta `lovelace/`.

## Instalación rápida (HACS y Configuración)
1. **HACS:** Añade el repositorio `https://github.com` como integración personalizada, descárgalo y reinicia Home Assistant.
2. **Configuración:** Ve a *Ajustes > Dispositivos y servicios > Añadir integración*, busca **PDF Invoice Parser** y selecciona el perfil correspondiente.

## Instalación de las tarjetas Lovelace
Los archivos YAML se encuentran en la carpeta `lovelace/` del repositorio:
* `lovelace/tarjeta_naturgy.yaml`
* `lovelace/tarjeta_tramos_horarios.yaml`
* `lovelace/grafica_consumo_vs_excedentes.yaml`

Para añadirlos en Home Assistant, crea una tarjeta de tipo **Manual** en tu panel, pega el código YAML del archivo correspondiente adaptando la entidad del sensor y guarda los cambios.

