from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio as rio
from rasterio.crs import CRS
from src.layers import state
from src.layers.raster_functions import RasterFunctions, extract_epsg


@dataclass
class RasterLayer(RasterFunctions):
    id: int
    name: str
    array: np.ndarray  # kształt (wysokość, szerokość, kanały)
    profile: rio.profiles.Profile
    epsg: int | None = None

    def __post_init__(self):
        state.layers_dict[self.id] = self
        state.layer_id += 1

        self.crs_label = f"EPSG:{self.epsg}" if self.epsg is not None else (
            self.profile["crs"].to_string() if self.profile.get("crs") else pd.NA
        )


    @staticmethod
    def read_raster(path: str | Path, name: str | None = None) -> "RasterLayer":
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
