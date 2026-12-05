from dataclasses import dataclass

import geopandas as gpd
import matplotlib.pyplot as plt


@dataclass
class VectorPlot:
    gdf: gpd.GeoDataFrame

    def default_plot(self, ax=None):
        if ax is not None:
            self.gdf.plot(ax=ax)
        else:
            self.gdf.plot()
