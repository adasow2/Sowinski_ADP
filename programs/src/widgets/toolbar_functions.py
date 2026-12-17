from pathlib import Path
from pyexpat.errors import messages
from tkinter import filedialog, messagebox, messagebox

from rasterio.enums import Resampling

from src.layers import state
from src.layers.raster import RasterLayer
from src.layers.vector import VectorLayer


class ToolbarFunctions:
    """Logika operacji wykonywanych z paska narzędzi na warstwach.

    Każda metoda korzysta z metod warstw rastrowych/wektorowych
    (``transform``, ``buffer``, ``centroid``, ``convex_hull``, ``simplify``,
    ``save``) i zwraca nową warstwę (która sama rejestruje się w stanie).
    """

    @staticmethod
    def read_file() -> str | None:
        filepath = filedialog.askopenfilename(
            title="Wybierz plik",
            filetypes=(
                ("Pliki wektorowe", "*.shp *.gpkg *.geojson"),
                ("Pliki rastrowe", "*.tif *.tiff"),
            ),
        )

        if not filepath:
            return None

        path = Path(filepath)
        suffix = path.suffix.lower()

        if suffix in {".shp", ".gpkg", ".geojson"}:
            VectorLayer.read_vector(str(path))
        elif suffix in {".tif", ".tiff"}:
            RasterLayer.read_raster(str(path))
        else:
            print(f"Nieobsługiwany format pliku: {path.suffix}")

        return str(path)

    # --- Operacje na warstwach (delegują do metod warstw) ---

    @staticmethod
    def reproject(layer, epsg: int):
        """Reprojekcja do podanego EPSG (raster i wektor)."""
        if isinstance(layer, RasterLayer):
            return layer.transform(epsg, Resampling.nearest)
        return layer.transform(epsg)

    @staticmethod
    def buffer(layer, dist: float):
        """Bufor (tylko warstwa wektorowa)."""
        return layer.buffer(dist)

    @staticmethod
    def centroid(layer):
        """Centroidy geometrii (tylko warstwa wektorowa)."""
        return layer.centroid()

    @staticmethod
    def convex_hull(layer):
        """Powłoka wypukła (tylko warstwa wektorowa)."""
        return layer.convex_hull()

    @staticmethod
    def simplify(layer, tolerance: float):
        """Uproszczenie geometrii (tylko warstwa wektorowa)."""
        return layer.simplify(tolerance)

    @staticmethod
    def save(layer) -> str | None:
        """Zapis warstwy do pliku; zwraca ścieżkę lub ``None``."""
        path = filedialog.asksaveasfilename(title="Zapisz warstwę")
        if not path:
            return None
        layer.save(path)
        return path

    @staticmethod
    def classify_rgb(layer):
        print(layer.array.shape)
        if layer.array.shape[-1] != 3:
            messagebox.showerror(
                title="błąd",
                message="Raster nie ma 3 kanałów",
            )
            return None
        return layer.classify_rgb()

    @staticmethod
    def dem_median_filter(layer):
        if layer.array.shape[-1] != 1:
            messagebox.showerror(
                title="błąd",
                message="Raster ma więcej niż 1 kanał"
            )
            return None
        return layer.dem_median_filter()

    @staticmethod
    def draw_profile(layer, step: float = 10.0):
        if layer.array.shape[-1] != 1:
            messagebox.showerror(
                title="Błąd",
                message="Generowanie profilu wysokościowego dostępne tylko dla rastrow jednokanałowych (np. DEM)."
            )
            return None
        return layer.draw_profile(step)
