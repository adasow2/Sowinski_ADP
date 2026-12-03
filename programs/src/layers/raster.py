import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
import rasterio as rio
from rasterio.crs import CRS
from rasterio.transform import array_bounds
from rasterio.warp import Resampling, calculate_default_transform, reproject
from src.layers import state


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

@dataclass
class RasterLayer:
    id: int
    name: str
    array: np.ndarray  # kształt (wysokość, szerokość, kanały)
    profile: rio.profiles.Profile
    epsg: Optional[int] = None

    def __post_init__(self):
        state.layers_dict[self.name] = self

        crs_label = f"EPSG:{self.epsg}" if self.epsg is not None else (
            self.profile["crs"].to_string() if self.profile.get("crs") else pd.NA
        )

        raster_row = {
            "id": state.layer_id,
            "nazwa": self.name,
            "wysokość": self.profile.get('height'),
            "szerokość": self.profile.get("width"),
            "crs": crs_label,
            "liczba kanałów": self.array.shape[2],
        }
        state.layers_table.loc[len(state.layers_table)] = raster_row
        state.layer_id += 1

    @staticmethod
    def read_raster(path: str | Path, name: Optional[str] = None) -> "RasterLayer":
        path = Path(path)
        layer_name = name if name else path.stem

        with rio.open(path) as src:
            # rasterio zwraca (kanały, wysokość, szerokość)
            raster_arr = src.read()
            raster_profile = src.profile.copy()
            epsg = extract_epsg(src.crs)

            # Jeśli udało się rozpoznać EPSG, ujednolicamy CRS w profilu
            if epsg is not None:
                raster_profile["crs"] = CRS.from_epsg(epsg)

        raster_arr_hwc = np.moveaxis(raster_arr, 0, -1)

        raster = RasterLayer(
            id=state.layer_id,
            name=layer_name,
            array=raster_arr_hwc,
            profile=raster_profile,
            epsg=epsg
        )

        return raster

    def save(self, output_path: str | Path) -> None:
        output_path = Path(output_path)

        arr_to_write = np.moveaxis(self.array, -1, 0)

        profile = self.profile.copy()
        profile.update(
            height=arr_to_write.shape[1],
            width=arr_to_write.shape[2],
            count=arr_to_write.shape[0],
            dtype=arr_to_write.dtype,
        )
        if self.epsg is not None:
            profile["crs"] = CRS.from_epsg(self.epsg)

        with rio.open(output_path, "w", **profile) as dst:
            dst.write(arr_to_write)

    def transform(self, epsg: str, resampling: Resampling) -> "RasterLayer":
        p = self.profile
        bounds = array_bounds(p.get('height'), p.get('width'), p.get('transform'))

        new_transform, new_width, new_height = calculate_default_transform(
            p.get("crs"),
            epsg,
            p.get('width'),
            p.get('height'),
            *bounds
        )

        channels = self.array.shape[2]
        src_chw = np.moveaxis(self.array, -1, 0)
        repr_arr = np.empty((channels, new_height, new_width), dtype=self.array.dtype)

        reproject(
            source=src_chw,
            destination=repr_arr,
            src_transform=p.get('transform'),
            src_crs=p.get('crs'),
            dst_transform=new_transform,
            dst_crs=epsg,
            resampling=resampling
        )

        repr_arr = np.moveaxis(repr_arr, 0, -1)

        dest_profile = p.copy()
        dest_profile.update(
            transform=new_transform,
            crs=epsg,
            width=new_width,
            height=new_height
        )

        new_epsg = extract_epsg(CRS.from_string(epsg)) if epsg.startswith("EPSG:") else None

        return RasterLayer(
            id=0,
            name="",
            array=repr_arr[..., np.newaxis] if repr_arr.ndim == 2 else repr_arr,
            profile=dest_profile,
            epsg=new_epsg
        )
