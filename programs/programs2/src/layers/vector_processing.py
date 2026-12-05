from dataclasses import dataclass
from typing import TYPE_CHECKING

import geopandas as gpd

if TYPE_CHECKING:
    from src.layers.vector import VectorLayer

@dataclass
class VectorFunctions:
    gdf: gpd.GeoDataFrame
    name: str

    def buffer(self, dist) -> "VectorLayer":
        from src.layers import state
        from src.layers.vector import VectorLayer

        buffer = self.gdf.copy()
        buffer.geometry = self.gdf.geometry.buffer(dist)


        return VectorLayer(
            name=f"{self.name}_buffered",
            gdf=buffer,
            id=state.layer_id
        )

    def transform(self, epsg) -> "VectorLayer":
        from src.layers import state
        from src.layers.vector import VectorLayer

        transformed = self.gdf.copy()
        transformed = transformed.to_crs(epsg=epsg)


        return VectorLayer(
            name=f"{self.name}_{epsg}",
            gdf=transformed,
            id=state.layer_id
        )

    def centroid(self) -> "VectorLayer":
        from src.layers import state
        from src.layers.vector import VectorLayer

        centroid = self.gdf.copy()
        centroid.geometry = centroid.centroid

        return VectorLayer(
            name=f"{self.name}_centroid",
            gdf=centroid,
            id=state.layer_id
        )

    def convex_hull(self) -> "VectorLayer":
        from src.layers import state
        from src.layers.vector import VectorLayer

        convex = self.gdf.copy()
        convex.geometry = convex.convex_hull

        return VectorLayer(
            name=f"{self.name}_convex_hull",
            gdf=convex,
            id=state.layer_id
        )

    def simplify(self, tolerance) -> "VectorLayer":
        from src.layers import state
        from src.layers.vector import VectorLayer

        simplified = self.gdf.copy()
        simplified.geometry = simplified.simplify(tolerance=tolerance)

        return VectorLayer(
            name=f"{self.name}_simplified",
            gdf=simplified,
            id=state.layer_id
        )
