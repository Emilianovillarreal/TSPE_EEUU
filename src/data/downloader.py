import os
import datetime as dt
from harmony import Client, Collection, Request
import logging

from src.config.settings import SPATIAL_BOX, EARTHDATA_USERNAME, EARTHDATA_PASSWORD, EARTHDATA_ENV, DATA_DIR, DIURNAL_HOURS, MAX_DAYS_BACK

# Configurar registro de logs
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DataDownloader:
    """Clase para manejar la descarga de datos TEMPO desde la API de Harmony de NASA."""
    
    def __init__(self):
        """Inicializa el cliente de Harmony con credenciales."""
        try:
            self.client = Client(env=EARTHDATA_ENV, auth=(EARTHDATA_USERNAME, EARTHDATA_PASSWORD))
            logger.info("Cliente de Harmony inicializado correctamente.")
        except Exception as e:
            logger.error(f"Fallo al inicializar el cliente de Harmony: {e}")
            raise

    def download_in_window(self, collection_id: str, variable: str, start_time: dt.datetime, stop_time: dt.datetime) -> list:
        """
        Descarga datos para una ventana temporal específica.
        
        Args:
            collection_id (str): ID de la colección de Harmony.
            variable (str): Ruta de la variable a descargar.
            start_time (datetime): Inicio de la ventana temporal.
            stop_time (datetime): Fin de la ventana temporal.
        
        Returns:
            list: Lista de rutas de archivos si tiene éxito, lista vacía en caso contrario.
        """
        os.makedirs(DATA_DIR, exist_ok=True)
        if not os.access(DATA_DIR, os.W_OK):
            logger.error(f"No hay permisos de escritura en el directorio {DATA_DIR}")
            raise PermissionError(f"No hay permisos de escritura en el directorio {DATA_DIR}")

        request = Request(
            collection=Collection(id=collection_id),
            spatial=SPATIAL_BOX,
            temporal={'start': start_time, 'stop': stop_time}
        )

        logger.info(f"Descargando {variable} para {start_time.strftime('%Y-%m-%d %H:%M')} UTC...")
        try:
            job_id = self.client.submit(request)
            logger.info(f"ID del trabajo: {job_id}")
            self.client.wait_for_processing(job_id, show_progress=True)
            results = self.client.download_all(job_id, directory=DATA_DIR, overwrite=True)
            paths = [r.result() for r in results]
            logger.info(f"Encontrados {len(paths)} archivos." if paths else "No se encontraron datos en esta ventana.")
            return paths
        except Exception as e:
            if "No matching granules found" in str(e):
                logger.info("No se encontraron datos (posiblemente no diurno o no disponible).")
            else:
                logger.error(f"Error en la descarga: {e}")
            return []

    def find_latest_data(self, no2_collection: str, hcho_collection: str, no2_variable: str, hcho_variable: str) -> tuple:
        """
        Itera hacia atrás para encontrar los datos más recientes de NO2 y HCHO.
        
        Args:
            no2_collection (str): ID de la colección de NO2.
            hcho_collection (str): ID de la colección de HCHO.
            no2_variable (str): Ruta de la variable de NO2.
            hcho_variable (str): Ruta de la variable de HCHO.
        
        Returns:
            tuple: (no2_paths, hcho_paths, fecha_encontrada) o ([], [], None) si no se encuentran datos.
        """
        current_time = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=12)  # Retroceder 12h por retraso de datos
        for days_back in range(MAX_DAYS_BACK + 1):
            base_date = current_time - dt.timedelta(days=days_back)
            logger.info(f"Verificando fecha: {base_date.strftime('%Y-%m-%d')} UTC (día {days_back + 1}/{MAX_DAYS_BACK + 1})")

            for hour in DIURNAL_HOURS:
                start_time = base_date.replace(hour=hour, minute=0, second=0, microsecond=0)
                stop_time = start_time + dt.timedelta(hours=1, microseconds=-1)

                no2_paths = self.download_in_window(no2_collection, no2_variable, start_time, stop_time)
                if not no2_paths:
                    continue

                hcho_paths = self.download_in_window(hcho_collection, hcho_variable, start_time, stop_time)
                if hcho_paths:
                    logger.info(f"¡Éxito! Datos encontrados para NO2 y HCHO en {start_time.strftime('%Y-%m-%d %H:%M')} UTC")
                    return no2_paths, hcho_paths, start_time

        logger.warning(f"No se encontraron datos en los últimos {MAX_DAYS_BACK} días. Verifica colecciones o credenciales.")
        return [], [], None