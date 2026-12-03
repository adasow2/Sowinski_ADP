import tkinter as tk
from tkinter import simpledialog, messagebox

from src.layers.raster import RasterLayer
from src.layers.state import layers_dict, layers_table
from src.menu_operations.read_raster import active_layer_windows
from rasterio.warp import Resampling


def reproject(layer_id):
    layer = layers_dict.get(
        layers_table.loc[layers_table["id"] == layer_id, "nazwa"].values[0]
    )
    if layer is None:
        messagebox.showerror("Błąd", "Nie znaleziono wybranej warstwy")
        return

    epsg_str = simpledialog.askstring(
        "Reprojektuj",
        "Podaj kod EPSG docelowy (np. 4326, 2180):",
        parent=tk._default_root
    )
    if not epsg_str:
        return

    try:
        epsg_code = int(epsg_str)
    except ValueError:
        messagebox.showerror("Błąd", "Kod EPSG musi być liczbą całkowitą")
        return

    try:
        new_layer = layer.transform(f"EPSG:{epsg_code}", Resampling.nearest)
        new_name = f"{layer.name}_EPSG{epsg_code}"

        counter = 1
        base_name = new_name
        while new_name in layers_dict:
            new_name = f"{base_name}_{counter}"
            counter += 1

        new_layer.id = layer_id
        new_layer.name = new_name
        layers_dict[new_name] = new_layer

        crs_label = f"EPSG:{new_layer.epsg}" if new_layer.epsg is not None else (
            new_layer.profile["crs"].to_string() if new_layer.profile.get("crs") else "Brak"
        )

        raster_row = {
            "id": layer_id,
            "nazwa": new_name,
            "wysokość": new_layer.profile.get('height'),
            "szerokość": new_layer.profile.get("width"),
            "crs": crs_label,
            "liczba kanałów": new_layer.array.shape[2],
        }
        layers_table.loc[len(layers_table)] = raster_row

        for callback in list(active_layer_windows):
            try:
                callback()
            except Exception:
                active_layer_windows.remove(callback)

        messagebox.showinfo("Sukces", f"Pomyślnie zreprojektowano do EPSG:{epsg_code}\nNowa warstwa: {new_name}")

    except Exception as e:
        messagebox.showerror("Błąd reprojekcji", str(e))