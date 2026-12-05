# %%
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import rasterio as rio
from rasterio.enums import Resampling
from rasterio.warp import calculate_default_transform, reproject
from scipy.ndimage import median_filter

dem_path = str(Path.cwd() /'data/lab1/DEM_kotlina_klodzka.tif')
red_path = str(Path.cwd() / 'data/2_algebra/B04.tif')
green_path = str(Path.cwd() / 'data/2_algebra/B03.tif')
blue_path = str(Path.cwd() / 'data/2_algebra/B02.tif')
nir_path = str(Path.cwd() / 'data/2_algebra/B08.tif')

# %% zadanie 1 - obliczanie i wizualizacja NDVI

with rio.open(red_path) as red_src, rio.open(nir_path) as nir_src:
    profile = red_src.profile.copy()
    red = red_src.read().astype(float)
    nir = nir_src.read().astype(float)

    red1 = np.clip((red - 1000) / 10000, 0, None)
    nir1 = np.clip((nir - 1000) / 10000, 0, None)

ndvi = np.divide(
    nir1 - red1,
    nir1 + red1,
    out=np.full_like(nir1, np.nan),
    where=((nir1 + red1) != 0) & (nir > 0) & (red > 0)
)

ndvi = np.moveaxis(ndvi, 0, -1)

plt.imshow(ndvi, cmap="RdYlGn", vmin=-1, vmax=1)
plt.colorbar(label = "NDVI")
plt.axis("off")
plt.show()
print(
    ndvi.min(),
    print(ndvi.mean())
)

# %% zadanie 2 - klasyfikacja DEM
with rio.open(dem_path) as src:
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

    xres = new_transform.a
    yres = abs(new_transform.e)

dy, dx = np.gradient(dem, yres, xres)

slope = np.degrees(
    np.arctan(np.sqrt(dx**2 + dy**2))
)

conditions = [
    slope <= 5,
    (slope > 5) & (slope <= 15),
    (slope > 15) & (slope <= 30),
    slope > 30
]

vals = list(range(4))

slope_class = np.select(conditions, vals)


plt.imshow(slope_class, cmap = "afmhot_r")
plt.colorbar(ticks = vals)
plt.axis("off")
plt.show()

# %% Zmodyfikuj algorytm zmiennego okna lokalnego aby zamiast nachylenia
#  brał pod uwagę wysokość terenu (progi wedle swojego uznania)

with rio.open(dem_path) as src:
    width = src.width
    height = src.height

    dem = src.read(
        1,
        window=(
            (height // 2, height),
            (width // 2, width)
        ),
        masked=True
    )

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
dem_smoothed[window_map == 30] = dem_30[window_map == 30]
dem_smoothed[window_map == 45] = dem_45[window_map == 45]

dem_smoothed = np.ma.array(
    dem_smoothed,
    mask=np.ma.getmaskarray(dem)
)

fig, axes = plt.subplots(1,2,figsize = (16,7))
vmin = dem.min()
vmax = dem.max()

axes[0].imshow(dem, cmap='terrain', vmin=vmin, vmax=vmax)
axes[0].set_title("Oryginalny DEM")

axes[1].imshow(dem_smoothed, cmap='terrain', vmin=vmin, vmax=vmax)
axes[1].set_title("Dem po wygładzeniu")

for ax in axes:
    ax.axis('off')

plt.tight_layout()
plt.show()
