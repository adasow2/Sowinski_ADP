# %%
from pathlib import Path  # noqa: I001

import geopandas as gpd
# pyrefly: ignore[missing-import]
import matplotlib.pyplot as plt
# pyrefly: ignore[missing-import]
import numpy as np
import rasterio as rio
from rasterio.merge import merge
import shapely

# %%
"""
Korzystając z geoportalu pobierz 4 sąsiadujące ze sobą
(w dowolnej konfiguracji) kawałki NMT. Poniższe zadania wykonaj dla
tych kawałków:

1. Połącz pobrane kawałki w 1 plik rastrowy oraz wyświetl go.


Korzystając z warstwy z gminami policz dla każdego przedziału
10m występującego w danych (np. 140-150, 150-160, 160-170 itd) w
której gminie jest najwięcej komórek w ramach danego przedziału
"""

data_path = Path.cwd() / 'data/3_integracja'
dem_path = data_path / 'dem_olsztyn'
raster_paths = [p for p in dem_path.iterdir() if p.suffix == '.asc']

# %%
rasters = []
for path in raster_paths:
    raster = rio.open(path)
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

raster_plt = np.moveaxis(mosaic, 0, -1)
raster_plt[raster_plt == -9999] = np.nan
plt.imshow(raster_plt, cmap='RdYlGn_r')
plt.show()

with rio.open(str(dem_path / 'dem_merged.tif'), 'w', **profile) as dst:
    dst.write(mosaic)

# %%
'''
zadanie 2
Stwórz i wyświetl 2 profile wysokościowe -
jeden idący idealnie po środku rastra w pionie i
jeden w poziomie

(linie profilu stwórz programistycznie dzieląc szerokośc i wysokość rastra
na pół, nie klikaj ich w qgisie). Pamiętaj o świadomym wyborze
interwałów próbek w profilu.
'''

with rio.open(str(dem_path / 'dem_merged.tif')) as src:
    dem = src.read(masked=True)
    profile = src.profile
    bounds = src.bounds
    transform = src.transform


left, bottom, right, top = bounds

height = dem.shape[1]
width = dem.shape[2]

half_h = height / 2
half_w = width / 2

cell_size = transform[0]

def save_line(coords: list, output):
    geom_line = shapely.LineString(
        coords
    )

    gdf = gpd.GeoDataFrame(
        geometry=[geom_line],
        crs="EPSG:2180"
    )
    gdf.to_file(output)


coord1 = (left + half_w * cell_size, bottom)
coord2 = (coord1[0], top)
coords = [coord1, coord2]

save_line(coords, str(dem_path / 'linia_w.gpkg'))

coord1 = (left, bottom + half_h * cell_size)
coord2 = (right, coord1[1])
coords = [coord1, coord2]

save_line(coords, str(dem_path / 'linia_h.gpkg'))

# %%
def generate_elevation_profile(profile_path, dem_path, sampling_interval):

    profile = gpd.read_file(profile_path)
    line = profile.geometry.iloc[0]

    with rio.open(dem_path) as src:

        distances = np.arange(0, line.length, sampling_interval)
        distances = np.append(distances, line.length)
        # Dlaczego do distances po np.arrange wykonujemy jeszcze np.append? Co to oznacza?

        # Wykorzystanie funkcji interpolate:
        sample_points = [
            line.interpolate(distance)
            for distance in distances
        ]

        coordinates = [(point.x, point.y) for point in sample_points]
        values = list(src.sample(coordinates, masked=True))
        elevations = [
            value[0] if not np.ma.is_masked(value[0]) else np.nan
            for value in values
        ]

    # Wyświetlenie profilu:
    plt.figure(figsize=(12, 5))
    plt.plot(distances, elevations)

    plt.title(f"Profil wysokościowy - próbka co {sampling_interval} m.") # Co oznacza "f" przed stringiem?
    plt.ylabel("Wysokość [m n.p.m.]")
    plt.grid()
    plt.show()

generate_elevation_profile(
    profile_path=str(dem_path / 'linia_w.gpkg'),
    dem_path=str(dem_path / 'dem_merged.tif'),
    sampling_interval=50
)

generate_elevation_profile(
    profile_path=str(dem_path / 'linia_h.gpkg'),
    dem_path=str(dem_path / 'dem_merged.tif'),
    sampling_interval=50
)

# %%
'''
Korzystając z warstwy z gminami policz dla każdego przedziału
10m występującego w danych (np. 140-150, 150-160, 160-170 itd) w
której gminie jest najwięcej komórek w ramach danego przedziału
'''
with rio.open('/home/ada-sow/Desktop/Sowinski_ADP/scripts/data/3_integracja/dem_merged.tif') as src:
    dem = src.read(masked = True)
    profile = src.profile
    bounds = src.bounds

gminy = gpd.read_file(str(data_path / 'A03_Granice_gmin.shp'))

gminy = gminy.to_crs(profile.get('crs'))

gminy_clip = gpd.clip(gminy, bounds)
gminy_clip['area'] = (gminy_clip.geometry.area / 1e6).round(2)

# %%
ranges = [
    [140, 150],
    [150, 160],
    [160, 170],
    [170, 180]
]

names = list(gminy_clip['JPT_NAZWA_'])

range_vals = {}

for name in names:
    for r in ranges:
        key = f"{name}_{r[0]}-{r[1]}"
        range_vals[key] = 0

# %%
dem_dict = {}

for gmina in names:
    gmina_gdf = gminy_clip[ gminy_clip['JPT_NAZWA_'] == gmina ]
    geom = (
        gmina_gdf
        .geometry
        .tolist()
    )

    with rio.open(dem_path) as src:
        dem, transform = mask(src, geom, crop=True)
        dem_dict[gmina] = dem

# %%
for r in ranges:
    for gmina, dem in dem_dict.items():
        count = int(np.count_nonzero((dem > r[0]) & (dem < r[1])))

        key = f"{gmina}_{r[0]}-{r[1]}"
        range_vals[key] = count

by_interval = {}
for key, value in range_vals.items():
    gmina, interval = key.rsplit("_", 1)
    by_interval.setdefault(interval, []).append((gmina, value))

best_by_interval = {
    interval: max(candidates, key=lambda item: item[1])
    for interval, candidates in by_interval.items()
}

for interval, (gmina, value) in best_by_interval.items():
    print(f"{interval}: {gmina} ({value})")
