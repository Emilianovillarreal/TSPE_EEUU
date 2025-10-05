from harmony.config import Environment
from harmony import BBox

# Configuración espacial
SPATIAL_BOX = BBox(w=-100, s=30, e=-90, n=40)  # Centro de EE.UU.: Oeste, Sur, Este, Norte

# Identificadores de colecciones TEMPO (V04, actualizadas hasta octubre 2025)
NO2_COLLECTION = "C3685896872-LARC_CLOUD"  # TEMPO NO2 L2 V04
HCHO_COLLECTION = "C3685912035-LARC_CLOUD"  # TEMPO HCHO L2 V04

# Rutas de variables
NO2_VARIABLE = "product/vertical_column_troposphere"
HCHO_VARIABLE = "product/vertical_column"

# Horas diurnas para TEMPO (UTC, típicas para Norteamérica)
DIURNAL_HOURS = list(range(13, 22))  # 13:00 a 21:00 UTC

# Credenciales de NASA EarthData (considerar variables de entorno en producción)
EARTHDATA_USERNAME = "grupopste1"
EARTHDATA_PASSWORD = "SanLuis.PSTE2025"
EARTHDATA_ENV = Environment.PROD

# Directorio de datos
DATA_DIR = "./data"

# Máximo número de días para buscar hacia atrás
MAX_DAYS_BACK = 30