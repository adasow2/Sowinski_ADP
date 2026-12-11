# %%
from pathlib import Path  # noqa: I001

# pyrefly: ignore[missing-import]
import matplotlib.pyplot as plt
# pyrefly: ignore[missing-import]
import numpy as np
import rasterio as rio
# pyrefly: ignore[missing-import]
from matplotlib.colors import LinearSegmentedColormap
from rasterio.merge import merge
import geopandas as gpd


# %%
data_path = Path.cwd() / 'data/3_integracja'
raster_files = [r for r in data_path.iterdir() if r.suffix == '.asc']

rasters = []

for r in raster_files:
    raster = rio.open(r)
    rasters.append(raster)

mosaic, transform = merge(rasters)
profile = rasters[0].profile
profile.update(
    height=mosaic.shape[1],
    width=mosaic.shape[2],
    transform=transform,
    crs='EPSG:2180',
    nodata=-9999
)

with rio.open(str(data_path / 'dem_merged.tif'), 'w', **profile) as dst:
    dst.write(mosaic)

# %%
points = gpd.read_file(str(data_path / 'punkty.gpkg'))
coords = [(p.x, p.y) for p in points.geometry]

with rio.open(str(data_path / 'dem_merged.tif')) as src:
    dem = src.read(masked=True)
    profile = src.profile
    values = list(src.sample(coords))

points['z'] = [v[0] for v in values]

print(points)

points.plot(
    column='z',
    cmap='copper',
    legend=True,
    markersize=100,
    edgecolor='black',
    linewidth=0.5
)
plt.title("wysokość terenu w punktach")
plt.show()
# %%
