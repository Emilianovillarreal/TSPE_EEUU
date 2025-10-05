import xarray as xr
import numpy as np
import logging

# Configurar registro de logs
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DataLoader:
    """Clase para manejar la carga de datos TEMPO desde archivos descargados."""
    
    @staticmethod
    def load_data(paths: list, variable: str) -> np.ndarray:
        """
        Carga el primer archivo de la lista para evitar inconsistencias de formas.
        
        Args:
            paths (list): Lista de rutas de archivos.
            variable (str): Ruta de la variable a extraer.
        
        Returns:
            np.ndarray: Valores de datos o None si falla la carga.
        """
        if not paths:
            logger.error("No se proporcionaron archivos para cargar.")
            return None

        try:
            data_tree = xr.open_datatree(paths[0])  # Usa solo el primer archivo
            data = data_tree[variable]
            logger.info(f"Datos cargados correctamente desde {paths[0]}")
            return data.values
        except Exception as e:
            logger.error(f"Error al cargar {paths[0]}: {e}")
            return None
