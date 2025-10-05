import sys
import os
# Agrega el directorio raíz del proyecto al camino de Python
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import datetime as dt
import logging
from src.config.settings import NO2_COLLECTION, HCHO_COLLECTION, NO2_VARIABLE, HCHO_VARIABLE
from src.data.downloader import DataDownloader
from src.data.loader import DataLoader
from src.processing.aqi import AQICalculator
from src.visualization.plotter import MapPlotter

# Configurar registro de logs
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def main():
    """Función principal para orquestar el análisis de calidad del aire con TEMPO."""
    logger.info("Iniciando análisis de calidad del aire con TEMPO...")

    # Descargar datos
    downloader = DataDownloader()
    no2_paths, hcho_paths, found_date = downloader.find_latest_data(
        NO2_COLLECTION, HCHO_COLLECTION, NO2_VARIABLE, HCHO_VARIABLE
    )

    if not no2_paths or not hcho_paths or found_date is None:
        logger.error("No se encontraron datos coincidentes. Verifica colecciones o credenciales.")
        return

    # Cargar datos
    no2_data = DataLoader.load_data(no2_paths, NO2_VARIABLE)
    hcho_data = DataLoader.load_data(hcho_paths, HCHO_VARIABLE)

    # Calcular AQI
    score, level, desc = AQICalculator.calculate_aqi(no2_data, hcho_data)
    if score is None:
        logger.error("No se pudo calcular el AQI.")
        return

    # Registrar resultados
    logger.info(f"\n=== RESULTADOS PARA {found_date.strftime('%Y-%m-%d %H:%M')} UTC ===")
    logger.info(f"Archivos NO2: {len(no2_paths)} | Archivos HCHO: {len(hcho_paths)}")
    logger.info(f"Índice de Calidad del Aire (AQI, aproximado): {score:.1f}")
    logger.info(f"Nivel: {level}")
    logger.info(f"Descripción: {desc}\n")

    # Graficar mapas
    MapPlotter.plot_map(no2_paths, NO2_VARIABLE, "Concentración de NO₂ (molec/cm²)")
    MapPlotter.plot_map(hcho_paths, HCHO_VARIABLE, "Concentración de HCHO (molec/cm²)")

if __name__ == "__main__":
    main()
