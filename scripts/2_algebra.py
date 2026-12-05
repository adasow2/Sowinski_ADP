# %%
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import rasterio as rio
from matplotlib.colors import ListedColormap
from rasterio.enums import Resampling
from rasterio.warp import calculate_default_transform, reproject
from scipy.ndimage import gaussian_filter, median_filter

# %%
data = Path.cwd() / "data/2_algebra"

with rio.open(str(data / 'B02.tif')) as blue, rio.open(str(data / 'B03.tif')) as green, rio.open(str(data / 'B04.tif')) as red, rio.open(str(data / 'B08.tif')) as nir:
    arr_red = red.read()
    arr_green = green.read()
    arr_blue = blue.read()

# %%
rgb = np.stack([
    arr_red.squeeze(0),
    arr_green.squeeze(0),
    arr_blue.squeeze(0),
])


classes = [1,2,3]

conditions = [
    (rgb[0] > rgb[1]) & (rgb[0] > rgb[2]),
    (rgb[1] > rgb[0]) & (rgb[1] > rgb[2]),
    (rgb[2] > rgb[0]) & (rgb[2] > rgb[1])
]

classified = np.select(conditions, classes)

cmap = ListedColormap(["blue", "green", "red"])
plt.imshow(classified, cmap=cmap, vmin=0, vmax=3)
plt.colorbar(ticks=[1,2,3])

plt.axis("off")
plt.show()

# %%
with rio.open(str(Path.cwd() / 'data/lab1/DEM_kotlina_klodzka.tif')) as src:


    new_crs = "EPSG:2180"

    new_transform, new_width, new_height = calculate_default_transform(
        src.crs,
        new_crs,
        src.width,
        src.height,
        *src.bounds
    )

    dem = np.empty((new_height, new_width), dtype=src.dtypes[0])

    reproject(
        source=src.read(1, masked=True),
        destination=dem,
        src_transform=src.transform,
        src_crs=src.crs,
        dst_transform=new_transform,
        dst_crs=new_crs,
        resampling=Resampling.bilinear
    )

# %%
with rio.open(str(Path.cwd() / 'data/lab1/DEM_kotlina_klodzka.tif')) as src:
    dem = src.read()
    profile = src.profile
