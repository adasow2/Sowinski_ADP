import re
from typing import TYPE_CHECKING, Any, Optional

import matplotlib.pyplot as plt
import numpy as np
import rasterio as rio
from rasterio.crs import CRS
from rasterio.enums import Resampling
from rasterio.warp import array_bounds, calculate_default_transform, reproject
from scipy.ndimage import median_filter

if TYPE_CHECKING:
    from src.layers.raster import RasterLayer

try:
    from pyproj import CRS as PyprojCRS
except ImportError:
    PyprojCRS = None


def extract_epsg(
    crs: Optional[CRS],
    min_confidence: int = 25,
    allow_authority_fallback: bool = True,
) -> Optional[int]:
    if crs is None:
        return None

    try:
        epsg = crs.to_epsg()
        if epsg is not None:
            return int(epsg)
    except Exception:
        pass

    if PyprojCRS is not None:
        try:
            p_crs = PyprojCRS.from_wkt(crs.to_wkt())
            epsg = p_crs.to_epsg(min_confidence=min_confidence)
            if epsg is not None:
                return int(epsg)
        except Exception:
            pass

    if allow_authority_fallback:
        wkt = crs.to_wkt()
        matches = re.findall(r'(?:AUTHORITY|ID)\["EPSG","?(\d+)"?\]', wkt)
        if matches:
            candidate = int(matches[-1])
            try:
                if CRS.from_epsg(candidate).is_valid:
                    return candidate
            except Exception:
                pass

    return None

class RasterFunctions:
    """Zbiór metod operujących na danych i metadanych warstwy rastrowej."""

    array: np.ndarray
    profile: dict[str, Any] | rio.profiles.Profile
    epsg: int | None
    name: str

    def transform(
        self,
        epsg: str | int | CRS,
        resampling: Resampling
    ) -> "RasterLayer":
        from src.layers.raster import RasterLayer, extract_epsg, state

        dst_crs = CRS.from_epsg(epsg) if isinstance(epsg, int) else CRS.from_user_input(epsg)
        p = self.profile
        bounds = array_bounds(p.get("height"), p.get("width"), p.get("transform"))

        new_transform, new_width, new_height = calculate_default_transform(
            p.get("crs"),
            dst_crs,
            p.get("width"),
            p.get("height"),
            *bounds,
        )

        channels = self.array.shape[2]
        src_chw = np.moveaxis(self.array, -1, 0)
        repr_arr = np.empty((channels, new_height, new_width), dtype=self.array.dtype)

        reproject(
            source=src_chw,
            destination=repr_arr,
            src_transform=p.get("transform"),
            src_crs=p.get("crs"),
            dst_transform=new_transform,
            dst_crs=dst_crs,
            resampling=resampling,
        )

        # (kanały, wysokość, szerokość) -> (wysokość, szerokość, kanały)
        repr_arr = np.moveaxis(repr_arr, 0, -1)
        if repr_arr.ndim == 2:
            repr_arr = repr_arr[..., np.newaxis]

        dest_profile = p.copy()
        dest_profile.update(
            transform=new_transform,
            crs=dst_crs,
            width=new_width,
            height=new_height,
        )

        new_epsg = extract_epsg(dst_crs)
        layer_name = self.name + "_reprojected"

        return RasterLayer(
            id=state.layer_id,
            name=layer_name,
            array=repr_arr,
            profile=dest_profile,
            epsg=new_epsg,
        )

    def classify_rgb(self):
        from src.layers.raster import RasterLayer, state

        rgb = self.array
        if rgb.ndim != 3 or rgb.shape[-1] < 3:
            raise ValueError(
                "Klasyfikacja RGB wymaga rastra z co najmniej 3 kanałami."
            )

        # Klasa = indeks kanału o największej wartości (1-based).
        classified = np.argmax(rgb[..., :3], axis=-1).astype(np.uint8) + 1
        # Utrzymujemy konwencję (wysokość, szerokość, kanały) -> (H, W, 1).
        classified = classified[..., np.newaxis]

        profile = self.profile.copy()
        profile.update(
            dtype="uint8",
            count=1,
            height=classified.shape[0],
            width=classified.shape[1],
        )

        return RasterLayer(
            id=state.layer_id,
            name=self.name + "_classified",
            array=classified,
            profile=profile,
            epsg=self.epsg,
        )

    def dem_median_filter(self):
        from src.layers.raster import RasterLayer, state
        dem = self.array.copy()
        profile = self.profile.copy()

        tresholds = [
            dem.mean() + dem.std() / 2,
            dem.mean() + 1.5 * dem.std(),
        ]

        window_map = np.zeros(dem.shape, dtype=np.uint8)
        window_map[dem < tresholds[0]] = 45
        window_map[(dem >= tresholds[0]) & (dem < tresholds[1])] = 30
        window_map[(dem >= tresholds[1])] = 15

        dem_15 = median_filter(dem, size = 15)
        dem_30 = median_filter(dem, size = 30)
        dem_45 = median_filter(dem, size = 45)

        dem_smoothed = dem.copy()
        dem_smoothed[window_map == 15] = dem_15[window_map == 15]
        dem_smoothed[window_map == 30] = dem_30[window_map == 30]
        dem_smoothed[window_map == 45] = dem_45[window_map == 45]

        dem_smoothed = np.ma.array(
            dem_smoothed,
            mask=np.ma.getmaskarray(dem)
        )

        return RasterLayer(
            array=dem_smoothed,
            id=state.layer_id,
            name=self.name + '_smoothed',
            profile=profile,
            epsg=self.epsg,
        )

    def draw_profile(self, step: float = 10.0):
        if self.array.shape[-1] != 1:
            raise ValueError("Generowanie profilu wysokościowego dostępne tylko dla rastrow jednokanałowych (np. DEM).")

        transform = self.profile.get('transform')
        pixel_size = abs(transform.a)

        step_cell = max(1, round(step / pixel_size))
        h = self.array.shape[0]
        w = self.array.shape[1]

        arr_2d = self.array[:, :, 0]
        # Handle masked arrays - fill masked values with NaN for plotting
        if isinstance(arr_2d, np.ma.MaskedArray):
            arr_2d = arr_2d.filled(np.nan)

        idx_w = np.arange(0, w, step_cell)
        line_horiz = arr_2d[h // 2, idx_w]
        dist_horiz_m = idx_w * pixel_size

        idx_h = np.arange(0, h, step_cell)
        line_vert = arr_2d[idx_h, w // 2]
        dist_vert_m = idx_h * pixel_size

        fig, ax = plt.subplots(figsize=(9, 4.8))

        ax.plot(dist_horiz_m, line_horiz, label="Profil poziomy (środek wysokości)", linewidth=1.8)
        ax.plot(dist_vert_m, line_vert, label="Profil pionowy (środek szerokości)", linewidth=1.8, linestyle="--")

        ax.set_title("Profile wysokościowe DEM (przez środek rastra)")
        ax.set_xlabel("Odległość wzdłuż profilu [m]")
        ax.set_ylabel("Wysokość [m n.p.m.]")
        ax.grid(True, linestyle=":", alpha=0.6)
        ax.legend()

        plt.tight_layout()
        plt.show()
