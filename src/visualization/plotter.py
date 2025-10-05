import xarray as xr
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
from xarray.plot.utils import label_from_attrs
import logging

# Configurar registro de logs
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class MapPlotter:
    """Clase para manejar la visualización de datos TEMPO en mapas."""

    @staticmethod
    def plot_map(paths: list, variable: str, title: str) -> None:
        """
        Genera y muestra un mapa para los datos proporcionados.

        Args:
            paths (list): Lista de rutas de archivos.
            variable (str): Ruta de la variable a graficar.
            title (str): Título del mapa.
        """
        if not paths:
            logger.error(f"No hay datos disponibles para graficar {title}.")
            return

        try:
            data_tree = xr.open_datatree(paths[0])  # Usa el primer archivo para consistencia
            data = data_tree[variable]
            lon = data_tree["geolocation/longitude"]
            lat = data_tree["geolocation/latitude"]

            proj = ccrs.PlateCarree()
            fig, ax = plt.subplots(figsize=(8, 5), subplot_kw={"projection": proj})
            ax.set_extent([-120, -70, 20, 55])
            ax.add_feature(cfeature.STATES, lw=0.3)
            ax.coastlines(resolution="50m", color="gray", linewidth=0.5)

            cont = ax.contourf(lon.values, lat.values, data.values, levels=50, transform=proj)
            cb = plt.colorbar(cont)
            cb.set_label(label_from_attrs(data))
            ax.set_title(f"{title} - {data.attrs.get('start_time', paths[0])}")
            plt.show()
            logger.info(f"Mapa generado correctamente para {title}.")
        except Exception as e:
            logger.error(f"Error al generar mapa para {title}: {e}")

    @staticmethod
    def plot_map_figure(paths: list, variable: str, title: str):
        """
        Misma funcionalidad que plot_map, pero devuelve la figura de matplotlib en lugar
        de hacer plt.show(). Esto permite incrustar la figura en una GUI.
        Devuelve: matplotlib.figure.Figure o None en caso de error.
        """
        if not paths:
            logger.error(f"No hay datos disponibles para graficar {title}.")
            return None

        try:
            data_tree = xr.open_datatree(paths[0])
            data = data_tree[variable]
            lon = data_tree["geolocation/longitude"]
            lat = data_tree["geolocation/latitude"]

            proj = ccrs.PlateCarree()
            fig, ax = plt.subplots(figsize=(8, 5), subplot_kw={"projection": proj})
            ax.set_extent([-120, -70, 20, 55])
            ax.add_feature(cfeature.STATES, lw=0.3)
            ax.coastlines(resolution="50m", linewidth=0.5)

            cont = ax.contourf(lon.values, lat.values, data.values, levels=50, transform=proj)
            cb = fig.colorbar(cont, ax=ax, orientation='vertical')
            cb.set_label(label_from_attrs(data))
            ax.set_title(f"{title} - {data.attrs.get('start_time', paths[0])}")

            logger.info(f"Figura generada correctamente para {title}.")
            return fig
        except Exception as e:
            logger.error(f"Error al generar figura para {title}: {e}")
            return None
