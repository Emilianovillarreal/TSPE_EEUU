import numpy as np
import logging

# Configurar registro de logs
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AQICalculator:
    """Clase para calcular un Índice de Calidad del Aire (AQI) simplificado basado en datos de NO2 y HCHO."""
    
    @staticmethod
    def calculate_aqi(no2: np.ndarray, hcho: np.ndarray) -> tuple:
        """
        Calcula el AQI basado en datos de NO2 y HCHO.
        
        Args:
            no2 (np.ndarray): Arreglo de datos de NO2.
            hcho (np.ndarray): Arreglo de datos de HCHO.
        
        Returns:
            tuple: (puntaje, nivel, descripción) o (None, None, None) si los datos no son válidos.
        """
        if no2 is None or hcho is None:
            logger.error("Datos de NO2 o HCHO no válidos.")
            return None, None, None

        try:
            no2_scaled = np.nanmean(no2) * 1e-15  # Escala según documentación de TEMPO
            hcho_scaled = np.nanmean(hcho) * 1e-15
            score = (no2_scaled + hcho_scaled) * 1000  # Fórmula simplificada de AQI

            if score <= 50:
                level = "🌿 BUENO"
                desc = "La calidad del aire es saludable."
            elif score <= 100:
                level = "😐 MODERADO"
                desc = "Puede afectar a personas sensibles."
            elif score <= 200:
                level = "⚠️ MALO"
                desc = "No se recomienda realizar actividad al aire libre."
            else:
                level = "☠️ PELIGROSO"
                desc = "El aire es muy contaminado y peligroso para la salud."

            logger.info(f"AQI calculado: {score:.1f} ({level})")
            return score, level, desc
        except Exception as e:
            logger.error(f"Error al calcular AQI: {e}")
            return None, None, None