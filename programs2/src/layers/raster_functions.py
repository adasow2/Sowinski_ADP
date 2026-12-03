import re
from typing import TYPE_CHECKING, Any, Optional

import numpy as np
import rasterio as rio
from rasterio.crs import CRS
from rasterio.enums import Resampling
from rasterio.warp import array_bounds, calculate_default_transform, reproject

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
