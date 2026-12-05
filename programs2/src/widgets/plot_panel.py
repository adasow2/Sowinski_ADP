"""Panel z wykresem matplotlib osadzony w oknie tkinter.

Zajmuje prawy obszar okna (obok listy warstw). Rysuje aktualnie zaznaczoną
warstwę (RasterLayer / VectorLayer) i udostępnia pasek nawigacji matplotlib
(zoom, pan, zapis).

Warstwy są wyświetlane na początku metodą ``default_plot()``. Gdy użytkownik
ustawi parametry z okna "Wyświetlanie" (przechowywane w ``layer.plot_info``),
wykres jest rysowany ponownie z uwzględnieniem tych parametrów.
"""

import tkinter as tk
from tkinter import ttk

import matplotlib
from matplotlib.backends.backend_tkagg import (
    FigureCanvasTkAgg,
    NavigationToolbar2Tk,
)
from matplotlib.figure import Figure
import matplotlib.pyplot as plt

from src.layers.raster import RasterLayer
from src.layers.vector import VectorLayer
matplotlib.use("TkAgg")

CMAPS = ["terrain", "RdYlGn", "afmhot", "Reds", "Blues", "Greens"]
COLORS = [
    ("czerwony", "red"),
    ("zielony", "green"),
    ("niebieski", "blue"),
    ("fioletowy", "purple"),
    ("żółty", "yellow"),
]

_PARAM_LABELS = {
    "cmap": "Mapa kolorów (cmap)",
    "reverse": "Odwróć cmap (reverse)",
    "color": "Kolor (color)",
    "column": "Kolumna atrybutu (column)",
    "cat_num": "Liczba kategorii (cat_num)",
    "min": "Wartość minimalna (min)",
    "max": "Wartość maksymalna (max)",
    "ticks": "Liczba ticków (ticks)",
    "low": "Percentyl dolny (low)",
    "high": "Percentyl górny (high)",
}


class PlotPanel(ttk.Frame):
    """Wykres matplotlib wypełniający prawy panel okna głównego."""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, padding=(5, 5), **kwargs)

        self.figure = Figure(figsize=(6, 4), dpi=100)
        self.ax = self.figure.add_subplot(111)
        self.cbar = None

        self._build_ui()

    def _build_ui(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        # Obszar samego wykresu (rozciąga się na całą dostępną przestrzeń).
        self.canvas = FigureCanvasTkAgg(self.figure, master=self)
        self.canvas_widget = self.canvas.get_tk_widget()
        self.canvas_widget.grid(row=0, column=0, sticky="nsew")

        # Pasek nawigacji matplotlib pod wykresem.
        self.nav_toolbar = NavigationToolbar2Tk(
            self.canvas, self, pack_toolbar=False
        )
        self.nav_toolbar.update()
        self.nav_toolbar.grid(row=1, column=0, sticky="ew")

    def show_layer(self, layer):
        """Rysuje podaną warstwę (lub czyści wykres, gdy ``None``).

        Gdy wszystkie parametry z ``plot_info`` są puste, warstwa jest rysowana
        metodą ``default_plot()``. W przeciwnym razie uwzględniane są ustawione
        parametry wyświetlania.
        """
        self.figure.clear()
        self.ax = self.figure.add_subplot(111)
        self.cbar = None

        if layer is None:
            self.ax.set_title("Brak zaznaczonej warstwy")
            self.ax.set_xticks([])
            self.ax.set_yticks([])
        elif hasattr(layer, "gdf"):
            self._plot_vector(layer)
        else:
            self._plot_raster(layer)

        self.canvas.draw_idle()

    @staticmethod
    def _info_active(info):
        """Czy któryś parametr z plot_info jest ustawiony (ma znaczenie)."""
        if not info:
            return False
        for val in info.values():
            if val is None or val == "" or val is False:
                continue
            return True
        return False

    def _get_cmap(self, layer):
        """Zwraca obiekt colormap uwzględniający cmap i reverse z plot_info."""
        info = layer.plot_info or {}
        cmap_name = info.get("cmap") or None
        reverse = bool(info.get("reverse") or False)
        if not cmap_name:
            return None
        try:
            return plt.get_cmap(cmap_name + ("_r" if reverse else ""))
        except ValueError:
            return plt.get_cmap(cmap_name)

    def _plot_vector(self, layer):
        import numpy as np

        info = layer.plot_info or {}
        column = info.get("column") or None
        color = info.get("color") or None
        cat_num = info.get("cat_num")
        cmap = self._get_cmap(layer)

        if not self._info_active(info):
            layer.default_plot(self.ax)
        else:
            kwargs = {}
            if column:
                kwargs["column"] = column
                try:
                    cat_num = int(cat_num) if cat_num not in (None, "") else None
                except (TypeError, ValueError):
                    cat_num = None
                if cat_num:
                    kwargs["legend"] = True
            if color:
                kwargs["color"] = dict(COLORS).get(color, color)
            if cmap is not None:
                kwargs["cmap"] = cmap
            layer.gdf.plot(ax=self.ax, **kwargs)

        self.ax.set_title(layer.name)
        self.ax.axis("off")

    def _plot_raster(self, layer):
            import numpy as np

            info = layer.plot_info or {}
            arr = layer.array.copy()

            # Pojedynczy kanał traktuj jako 2D.
            if arr.ndim == 3 and arr.shape[-1] == 1:
                arr = arr[:, :, 0]

            cmap = self._get_cmap(layer)
            low = info.get("low")
            high = info.get("high")
            min_val = info.get("min")
            max_val = info.get("max")

            if not self._info_active(info):
                layer.default_plot(self.ax)
            elif arr.ndim == 3:
                low_val = 2.0 if low is None else float(low)
                high_val = 98.0 if high is None else float(high)

                img = arr.astype(np.float32, copy=True)

                for i in range(img.shape[-1]):
                    ch = img[:, :, i]
                    valid = ch[np.isfinite(ch)]
                    if valid.size == 0:
                        img[:, :, i] = 0.0
                        continue

                    low_p, high_p = np.percentile(valid, [low_val, high_val])
                    denom = high_p - low_p

                    if denom > 0:
                        img[:, :, i] = np.clip((ch - low_p) / denom, 0.0, 1.0)
                    else:
                        img[:, :, i] = 0.0

                img = np.nan_to_num(img, nan=0.0, posinf=1.0, neginf=0.0)
                self.ax.imshow(img)
                self.ax.axis("off")
            else:
                # Pojedynczy kanał: cmap + min/max + colorbar.
                flat = np.ravel(arr)
                vmin = float(min_val) if min_val is not None else float(np.nanmin(flat))
                vmax = float(max_val) if max_val is not None else float(np.nanmax(flat))
                if vmax == vmin:
                    vmax = vmin + 1

                im = self.ax.imshow(arr, cmap=cmap, vmin=vmin, vmax=vmax)
                self.ax.axis("off")

                self.cbar = self.ax.figure.colorbar(
                    im,
                    ax=self.ax,
                    fraction=0.046,
                    pad=0.04,
                )
                self.cbar.set_label(layer.name)

            self.ax.set_title(layer.name)

    def clear(self):
        self.show_layer(None)


class DisplayDialog(tk.Toplevel):
    """Okno z dostępnymi parametrami wyświetlania warstwy (plot_info)."""

    def __init__(self, parent, layer, on_apply):
        super().__init__(parent)
        self.title(f"Wyświetlanie — {layer.name}")
        self.layer = layer
        self.on_apply = on_apply
        self.transient(parent)
        self.grab_set()

        self.vars = {}
        self._build_ui()

    def _build_ui(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        frame = ttk.Frame(self, padding=(12, 12))
        frame.grid(row=0, column=0, sticky="nsew")
        frame.columnconfigure(1, weight=1)

        params = self._params_for_layer()
        row = 0
        for key in params:
            if key not in self.layer.plot_info:
                continue
            ttk.Label(frame, text=_PARAM_LABELS.get(key, key)).grid(
                row=row, column=0, sticky="w", pady=4
            )
            control = self._make_control(frame, key)
            control.grid(row=row, column=1, sticky="ew", pady=4, padx=(6, 0))
            row += 1

        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=row, column=0, columnspan=2, pady=(14, 0), sticky="e")
        ttk.Button(btn_frame, text="Zastosuj", command=self._apply).pack(
            side=tk.RIGHT, padx=4
        )
        ttk.Button(btn_frame, text="Reset", command=self._reset).pack(
            side=tk.RIGHT, padx=4
        )
        ttk.Button(btn_frame, text="Anuluj", command=self.destroy).pack(
            side=tk.RIGHT
        )

    def _params_for_layer(self):
        if hasattr(self.layer, "gdf"):
            return ["cmap", "color", "column", "cat_num", "reverse"]
        array = getattr(self.layer, "array", None)
        if array is not None and getattr(array, "ndim", 0) == 3 and array.shape[-1] > 1:
            return ["low", "high"]
        return ["cmap", "reverse", "min", "max", "ticks"]

    def _make_control(self, parent, key):
        current = self.layer.plot_info.get(key)

        if key == "cmap":
            var = tk.StringVar(value=current or "")
            cb = ttk.Combobox(
                parent, textvariable=var, values=CMAPS, state="readonly"
            )
            self.vars[key] = var
            return cb

        if key == "reverse":
            var = tk.BooleanVar(value=bool(current))
            cb = ttk.Checkbutton(parent, text="Odwróć colormap", variable=var)
            self.vars[key] = var
            return cb

        if key == "color":
            var = tk.StringVar(value=current or "")
            cb = ttk.Combobox(
                parent,
                textvariable=var,
                values=[label for label, _ in COLORS],
                state="readonly",
            )
            self.vars[key] = var
            return cb

        if key == "column":
            var = tk.StringVar(value=current or "")
            columns = [c for c in self.layer.gdf.columns if c != "geometry"]
            cb = ttk.Combobox(parent, textvariable=var, values=columns)
            self.vars[key] = var
            return cb

        # Pola numeryczne: cat_num, min, max, ticks, low, high.
        var = tk.StringVar(value="" if current is None else str(current))
        ent = ttk.Entry(parent, textvariable=var)
        self.vars[key] = var
        return ent

    def _apply(self):
        info = self.layer.plot_info
        for key, var in self.vars.items():
            if key == "reverse":
                info[key] = bool(var.get())
            elif key in {"cat_num", "min", "max", "ticks", "low", "high"}:
                text = var.get().strip()
                try:
                    info[key] = float(text) if text != "" else None
                except ValueError:
                    info[key] = None
            else:
                info[key] = var.get().strip() or None
        if self.on_apply:
            self.on_apply()
        self.destroy()

    def _reset(self):
        info = self.layer.plot_info
        for key in info:
            info[key] = None
        if self.on_apply:
            self.on_apply()
        self.destroy()
