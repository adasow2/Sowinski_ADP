# %%
import rasterio as rio
from rasterio.enums import Resampling
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
from PIL import Image
from rasterio.transform import from_bounds
from typing import Any


# %%
'''
Wykorzystując narzędzie nałożenia siatki na https://mapgridder.com/map zrób
zrzut ekranu dowolnego obszaru na ziemi a następnie dokonaj jego georeferencji i wyświetl w QGIS.
'''
data_path = str(
    Path()
    .cwd() / 'data/lab1'
)

with rio.open(data_path + '\\radom.png') as src:
    image = src.read()
    image = image[:3]

    h = src.height
    w = src.width

    left = 21
    bottom = 51 + 20/60
    right = 21 + 10/60
    top = 51 + 30/60

    transform = from_bounds(
        left,
        bottom,
        right,
        top,
        w,
        h
    )

with rio.open(
    data_path + '//test.tif',
    'w',
    driver='GTiff',
    height=h,
    width=w,
    count=3,
    dtype=image.dtype,
    crs='EPSG:4326',
    transform=transform
) as dst:
    dst.write(image)

# %%
"""
Przygotuj 4 zestawy próbek z DEM Kotliny Kłodzkiej: 3 losowe próbki, 30, 300 i 3000.
Następnie dla każdego zbioru oblicz średnią wysokość. Porównaj ją ze średnią wysokością całego zbioru.
"""

with rio.open(data_path + '//DEM_kotlina_klodzka.tif') as src:
    arr = np.array(src.read())
    profile = src.profile
    transform = src.transform

arr_sample = arr.ravel()

s30 = np.mean(np.random.choice(arr_sample, 30))
s300 = np.mean( np.random.choice(arr_sample, 300))
s3k = np.mean(np.random.choice(arr_sample, 3000))

print(
    f'średnia wysokość zbioru: {np.mean(arr)}',
    f'średnia wysokość 30 próbek: {s30}',
    f'średnia wysokość 300 próbek: {s300}' ,
    f'średnia wysokość 3000 próbek: {s3k}',
    sep = '\n'
)

# %%
'''
Znajdz najwyższy punkt obszaru a następnie podaj jego współrzędne geograficzne (x,y).
'''
coords = np.where(arr == arr.max())[1:]
transform = profile.get('transform')

minx = transform[2]
miny = transform[:-1]

x_size = transform[0]
y_size = abs(transform[4])
