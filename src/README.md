Análisis de Calidad del Aire con TEMPO

Este proyecto recupera, procesa y visualiza datos de calidad del aire (NO₂ y HCHO) del instrumento TEMPO de la NASA utilizando la API de Harmony. Calcula un Índice de Calidad del Aire (AQI) simplificado y genera mapas para la región central de EE.UU.

Configuración





Instalar dependencias:

pip install -r requirements.txt



Credenciales de NASA EarthData:





Regístrate en https://urs.earthdata.nasa.gov/.



Actualiza las credenciales en src/config/settings.py o usa variables de entorno.



Ejecutar el programa:

python src/main.py

Estructura del Proyecto





src/config/: Configuraciones (por ejemplo, caja espacial, IDs de colecciones).



src/data/: Lógica para descargar y cargar datos.



src/processing/: Cálculo del AQI.



src/visualization/: Lógica para graficar mapas.



src/main.py: Script principal para orquestar el flujo de trabajo.

Requisitos

Consulta requirements.txt para las dependencias.

Notas





El script busca los datos más recientes en los últimos 30 días.



Los datos se descargan en el directorio ./data.



Los mapas se generan usando Cartopy y Matplotlib.