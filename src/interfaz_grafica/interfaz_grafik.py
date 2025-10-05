"""
Interfaz gráfica sencilla para orquestar el flujo del proyecto TEMPO (descarga, carga, AQI y mapeo).
Archivo: src/gui/main_gui.py

Cómo usar:
    python src/gui/main_gui.py

Requisitos:
    - Python 3.8+
    - Tkinter (incluido en la mayoría de instalaciones de Python)
    - Las dependencias del proyecto (harmony, xarray, matplotlib, etc.)

Esta GUI no reescribe tu código existente: importa las clases que ya proporcionaste
(DataDownloader, DataLoader, AQICalculator, MapPlotter) y ofrece botones para ejecutar
cada paso y ver los resultados en la interfaz.

Nota: MapPlotter.plot_map puede abrir ventanas de matplotlib externas. Esta GUI
simple delega la visualización de mapas a MapPlotter.
"""

import sys
import os
import threading
import datetime as dt
import traceback
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox

# Añadir ruta raíz del proyecto para resolver imports relativos
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src.config import settings
from src.data.downloader import DataDownloader
from src.data.loader import DataLoader
from src.processing.aqi import AQICalculator
from src.visualization.plotter import MapPlotter

import logging
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# Configurar logger global para que escriba en la ventana de texto
logger = logging.getLogger('aq_gui')
logger.setLevel(logging.INFO)

class TextHandler(logging.Handler):
    """Logging handler que escribe en un widget Text o ScrolledText."""
    def __init__(self, text_widget):
        super().__init__()
        self.text_widget = text_widget

    def emit(self, record):
        try:
            msg = self.format(record) + "\n"
            # Insertar texto de forma segura desde el hilo principal si es necesario
            def append():
                self.text_widget.configure(state='normal')
                self.text_widget.insert(tk.END, msg)
                self.text_widget.see(tk.END)
                self.text_widget.configure(state='disabled')
            self.text_widget.after(0, append)
        except Exception:
            pass

class AirQualityGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("TEMPO - Analizador de Calidad del Aire")
        self.geometry("900x650")

        self.create_widgets()
        self.downloader = None
        self.no2_paths = []
        self.hcho_paths = []
        self.found_date = None

    def create_widgets(self):
        # Panel superior: botones de control
        frame_top = ttk.Frame(self)
        frame_top.pack(fill='x', padx=8, pady=8)

        self.btn_init = ttk.Button(frame_top, text="Inicializar cliente", command=self.init_client)
        self.btn_init.pack(side='left', padx=4)

        self.btn_find = ttk.Button(frame_top, text="Buscar datos (NO2+HCHO)", command=self.threaded(self.find_data))
        self.btn_find.pack(side='left', padx=4)

        self.btn_calc = ttk.Button(frame_top, text="Calcular AQI", command=self.threaded(self.calc_aqi), state='disabled')
        self.btn_calc.pack(side='left', padx=4)

        self.btn_maps = ttk.Button(frame_top, text="Graficar mapas", command=self.threaded(self.plot_maps), state='disabled')
        self.btn_maps.pack(side='left', padx=4)

        self.btn_show_settings = ttk.Button(frame_top, text="Ver settings", command=self.show_settings)
        self.btn_show_settings.pack(side='left', padx=4)

        # Panel central: resultados y status
        frame_center = ttk.Frame(self)
        frame_center.pack(fill='both', expand=True, padx=8, pady=(0,8))

        # Subpanel de resultados
        frame_results = ttk.LabelFrame(frame_center, text="Resultados")
        frame_results.pack(side='left', fill='y', padx=(0,8), pady=4)

        ttk.Label(frame_results, text="Fecha encontrada:").grid(row=0, column=0, sticky='w', padx=4, pady=4)
        self.lbl_date = ttk.Label(frame_results, text="N/A")
        self.lbl_date.grid(row=0, column=1, sticky='w', padx=4, pady=4)

        ttk.Label(frame_results, text="Archivos NO2:").grid(row=1, column=0, sticky='w', padx=4, pady=4)
        self.lbl_no2 = ttk.Label(frame_results, text="0")
        self.lbl_no2.grid(row=1, column=1, sticky='w', padx=4, pady=4)

        ttk.Label(frame_results, text="Archivos HCHO:").grid(row=2, column=0, sticky='w', padx=4, pady=4)
        self.lbl_hcho = ttk.Label(frame_results, text="0")
        self.lbl_hcho.grid(row=2, column=1, sticky='w', padx=4, pady=4)

        ttk.Label(frame_results, text="AQI (aprox):").grid(row=3, column=0, sticky='w', padx=4, pady=4)
        self.lbl_aqi = ttk.Label(frame_results, text="N/A")
        self.lbl_aqi.grid(row=3, column=1, sticky='w', padx=4, pady=4)

        ttk.Label(frame_results, text="Nivel:").grid(row=4, column=0, sticky='w', padx=4, pady=4)
        self.lbl_level = ttk.Label(frame_results, text="N/A")
        self.lbl_level.grid(row=4, column=1, sticky='w', padx=4, pady=4)

        ttk.Label(frame_results, text="Descripción:").grid(row=5, column=0, sticky='nw', padx=4, pady=4)
        self.txt_desc = tk.Text(frame_results, width=40, height=4, wrap='word')
        self.txt_desc.grid(row=5, column=1, sticky='w', padx=4, pady=4)
        self.txt_desc.configure(state='disabled')

        # Panel derecho: logs
        frame_logs = ttk.LabelFrame(frame_center, text="Logs / Salida")
        frame_logs.pack(side='left', fill='both', expand=True)

        self.log_text = scrolledtext.ScrolledText(frame_logs, state='disabled', wrap='word')
        self.log_text.pack(fill='both', expand=True, padx=4, pady=4)

        # Logger handler
        handler = TextHandler(self.log_text)
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        handler.setFormatter(formatter)
        logger.addHandler(handler)

        # Panel inferior: créditos y ayuda
        frame_bottom = ttk.Frame(self)
        frame_bottom.pack(fill='x', padx=8, pady=4)
        ttk.Label(frame_bottom, text="Proyecto TEMPO — Interfaz GUI ligera").pack(side='left')
        ttk.Label(frame_bottom, text="(Presiona 'Inicializar cliente' antes de buscar datos)").pack(side='right')

    def threaded(self, fn):
        """Conveniencia: envolver función en hilo para no bloquear la UI."""
        def wrapper():
            thread = threading.Thread(target=self._run_with_catch, args=(fn,))
            thread.daemon = True
            thread.start()
        return wrapper

    def _run_with_catch(self, fn):
        try:
            fn()
        except Exception as e:
            err = traceback.format_exc()
            logger.error(f"Excepción en operación: {e}\n{err}")
            messagebox.showerror("Error", f"Ocurrió un error: {e}")
        finally:
            # Siempre habilitar botones después de una operación
            self.enable_buttons()

    def init_client(self):
        logger.info("Inicializando cliente de Harmony y DataDownloader...")
        try:
            self.downloader = DataDownloader()
            logger.info("Cliente inicializado. Ya puedes buscar datos.")
            self.btn_find.config(state='normal')
        except Exception as e:
            logger.error(f"Error al inicializar cliente: {e}")
            messagebox.showerror("Error", f"No se pudo inicializar el cliente: {e}")

    def find_data(self):
        self.disable_buttons()
        logger.info("Buscando los datos más recientes (NO2 y HCHO)...")
        if self.downloader is None:
            logger.info("Inicializando downloader automáticamente...")
            try:
                self.downloader = DataDownloader()
            except Exception as e:
                logger.error(f"No se puede inicializar downloader: {e}")
                self.enable_buttons()
                return

        no2_paths, hcho_paths, found_date = self.downloader.find_latest_data(
            settings.NO2_COLLECTION, settings.HCHO_COLLECTION,
            settings.NO2_VARIABLE, settings.HCHO_VARIABLE
        )

        self.no2_paths = no2_paths
        self.hcho_paths = hcho_paths
        self.found_date = found_date

        self.lbl_no2.config(text=str(len(no2_paths)))
        self.lbl_hcho.config(text=str(len(hcho_paths)))
        self.lbl_date.config(text=found_date.strftime('%Y-%m-%d %H:%M') if found_date else 'N/A')

        if no2_paths and hcho_paths:
            logger.info("Datos encontrados. Puedes calcular AQI o graficar mapas.")
            self.btn_calc.config(state='normal')
            self.btn_maps.config(state='normal')
        else:
            logger.warning("No se encontraron datos coincidentes.")

    def calc_aqi(self):
        self.disable_buttons()
        logger.info("Cargando datos y calculando AQI...")
        try:
            no2_data = DataLoader.load_data(self.no2_paths, settings.NO2_VARIABLE)
            hcho_data = DataLoader.load_data(self.hcho_paths, settings.HCHO_VARIABLE)

            score, level, desc = AQICalculator.calculate_aqi(no2_data, hcho_data)
            if score is None:
                logger.error("No se pudo calcular el AQI.")
                return

            self.lbl_aqi.config(text=f"{score:.1f}")
            self.lbl_level.config(text=level)
            self.txt_desc.configure(state='normal')
            self.txt_desc.delete('1.0', tk.END)
            self.txt_desc.insert(tk.END, desc)
            self.txt_desc.configure(state='disabled')

            logger.info(f"AQI: {score:.1f} | {level}")
        except Exception as e:
            logger.error(f"Error al calcular AQI: {e}")
            raise

    def plot_maps(self):
        self.disable_buttons()
        logger.info("Generando mapas con MapPlotter (se abrirán ventanas de matplotlib si corresponde)...")
        try:
            if not self.no2_paths or not self.hcho_paths:
                logger.error("No hay archivos para graficar. Ejecuta 'Buscar datos' primero.")
                return

            datasets = [
                (self.no2_paths, settings.NO2_VARIABLE, "Concentración de NO₂ (molec/cm²)"),
                (self.hcho_paths, settings.HCHO_VARIABLE, "Concentración de HCHO (molec/cm²)")
            ]

            for paths, var, title in datasets:
                # Si MapPlotter expone una función que devuelve la figura, la incrustamos en la GUI
                if hasattr(MapPlotter, 'plot_map_figure'):
                    try:
                        fig = MapPlotter.plot_map_figure(paths, var, title)
                        if fig is None:
                            logger.warning(f"MapPlotter.plot_map_figure devolvió None para {title}. Intentando plot_map (ventana externa).")
                            MapPlotter.plot_map(paths, var, title)
                            continue

                        win = tk.Toplevel(self)
                        win.title(title)
                        canvas = FigureCanvasTkAgg(fig, master=win)
                        canvas.draw()
                        canvas.get_tk_widget().pack(fill='both', expand=True)
                    except Exception as e:
                        logger.error(f"Error al incrustar figura para {title}: {e}. Se usará plot_map externo.")
                        MapPlotter.plot_map(paths, var, title)
                else:
                    # Comportamiento por defecto: dejar que MapPlotter abra ventanas externas
                    logger.info("MapPlotter no implementa 'plot_map_figure'. Se abrirán ventanas externas para los mapas.")
                    MapPlotter.plot_map(paths, var, title)

            logger.info("Mapas generados.")
        except Exception as e:
            logger.error(f"Error al graficar mapas: {e}")
            raise

    def show_settings(self):
        txt = (
            f"SPATIAL_BOX: {settings.SPATIAL_BOX}\n"
            f"NO2_COLLECTION: {settings.NO2_COLLECTION}\n"
            f"HCHO_COLLECTION: {settings.HCHO_COLLECTION}\n"
            f"NO2_VARIABLE: {settings.NO2_VARIABLE}\n"
            f"HCHO_VARIABLE: {settings.HCHO_VARIABLE}\n"
            f"DATA_DIR: {settings.DATA_DIR}\n"
            f"DIURNAL_HOURS: {settings.DIURNAL_HOURS}\n"
            f"MAX_DAYS_BACK: {settings.MAX_DAYS_BACK}\n"
        )
        messagebox.showinfo("Settings", txt)

    def disable_buttons(self):
        self.btn_init.config(state='disabled')
        self.btn_find.config(state='disabled')
        self.btn_calc.config(state='disabled')
        self.btn_maps.config(state='disabled')

    def enable_buttons(self):
        self.btn_init.config(state='normal')
        self.btn_find.config(state='normal')
        # Habilitar calc/maps sólo si hay datos
        if self.no2_paths and self.hcho_paths:
            self.btn_calc.config(state='normal')
            self.btn_maps.config(state='normal')
        else:
            self.btn_calc.config(state='disabled')
            self.btn_maps.config(state='disabled')

if __name__ == '__main__':
    app = AirQualityGUI()
    app.mainloop()
