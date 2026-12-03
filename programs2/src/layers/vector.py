from dataclasses import dataclass

import geopandas as gpd
from src.layers import state


@dataclass
class VectorLayer:
    name: str
    id: int
    gdf: gpd.GeoDataFrame

    def __post_init__(self):
        self.crs_label = f"EPSG:{self.gdf.crs.to_epsg()}"

        state.layers_dict[self.id] = self
        state.layer_id += 1

    @staticmethod
    def read_vector(path: str, name: str) -> "VectorLayer":
        gdf_vector = gpd.read_file(path)

        vector_layer = VectorLayer(
            name=name,
            id=state.layer_id,
            gdf=gdf_vector
        )

        return vector_layer

    def save(self, output_path):
        self.gdf.to_file(output_path)
