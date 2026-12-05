from dataclasses import dataclass
from pathlib import Path

import geopandas as gpd
from src.layers import state
from src.layers.vector_plot import VectorPlot
from src.layers.vector_processing import VectorFunctions


@dataclass
class VectorLayer(VectorFunctions, VectorPlot):
    name: str
    id: int
    gdf: gpd.GeoDataFrame

    def __post_init__(self):
        self.crs_label = f"EPSG:{self.gdf.crs.to_epsg()}"

        self.info = {
            "epsg": f"EPSG: {self.gdf.crs.to_epsg()}",
            "geometria": self.gdf.geom_type[0],
            "liczba obiektów": len(self.gdf)
        }

        state.layers_dict[self.id] = self
        state.layer_id += 1
        state.notify_observers()

        self.plot_info = {
            'cmap': None,
            'color': None,
            'column': None,
            'cat_num': None,
            'reverse': None
        }
    @staticmethod
    def read_vector(path: str, name: str | None = None) -> "VectorLayer":
        gdf_vector = gpd.read_file(path)

        layer_path = Path(path)
        layer_name = name if name else layer_path.stem

        vector_layer = VectorLayer(
            name=layer_name,
            id=state.layer_id,
            gdf=gdf_vector
        )

        return vector_layer

    def save(self, output_path):
        self.gdf.to_file(output_path)
