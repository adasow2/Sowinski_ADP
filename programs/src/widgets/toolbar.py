import tkinter as tk
from collections.abc import Callable
from tkinter import messagebox, simpledialog, ttk

from src.layers import state
from src.widgets.toolbar_functions import ToolbarFunctions as tf


class Toolbar(ttk.Frame):
  """Pasek narzędzi osadzany na górze okna głównego."""

  def __init__(
      self,
      parent,
      on_file_loaded: Callable[[str], None] | None = None,
      on_remove_layer: Callable[[], None] | None = None,
      on_layer_added: Callable[[object], None] | None = None,
      on_display_layer: Callable[[], None] | None = None,
      **kwargs,
  ):
    super().__init__(parent, padding=(5, 5), **kwargs)
    self.on_file_loaded = on_file_loaded
    self.on_remove_layer = on_remove_layer
    self.on_layer_added = on_layer_added
    self.on_display_layer = on_display_layer
    self._build_ui()

  def _buttons(self) -> list[dict]:
    """Lista elementów paska: zwykły przycisk lub menu rozwijane."""
    return [
        {
            "text": "Wczytaj Plik",
            "command": self._handle_read_file,
            "style": "Accent.TButton",
        },
        {"text": "Zapisz", "command": self._handle_save},
        {"text": "Usuń warstwę", "command": self._handle_remove_layer},
        {"text": "Wyświetlanie", "command": self._handle_display},
        {
            "text": "Funkcje wektorowe",
            "menu": [
                {"label": "Transformacja", "command": self._handle_reproject},
                {"label": "Bufor", "command": self._handle_buffer},
                {"label": "Centroid", "command": self._handle_centroid},
                {"label": "Convex Hull", "command": self._handle_convex_hull},
                {"label": "Uprość", "command": self._handle_simplify},
            ],
        },
        {
            'text': 'Funkcje rastrowe',
            'menu': [
                {'label': 'Transformacja', "command": self._handle_reproject},
                {'label': 'Klasyfikacja RGB', "command": self._handle_classify_rgb},
                {'label': 'Wygładzanie DEM', "command": self._handle_dem_median_filter},
                {'label': 'Profil wysokościowy', "command": self._handle_draw_profile}
            ]
        },

    ]

  def _create_menu(self, items: list[dict]) -> tk.Menu:
    menu = tk.Menu(self, tearoff=0)
    for item in items:
      if item.get("separator"):
        menu.add_separator()
      else:
        menu.add_command(label=item["label"], command=item["command"])
    return menu

  def _build_ui(self):
    for spec in self._buttons():
      if "menu" in spec:
        btn = ttk.Menubutton(
            self,
            text=spec["text"],
            menu=self._create_menu(spec["menu"]),
            style=spec.get("style", "TMenubutton"),
        )
      else:
        btn = ttk.Button(
            self,
            text=spec["text"],
            command=spec["command"],
            style=spec.get("style", "TButton"),
        )
      btn.pack(side=tk.LEFT, padx=(0, 5))

  # --- Pomocnicze ---

  def _selected_layer(self):
    layer = state.selected_layer
    if layer is None:
      messagebox.showinfo(
          "Brak warstwy", "Najpierw zaznacz warstwę na liście."
      )
    return layer

  def _require_vector(self, layer) -> bool:
    if not hasattr(layer, "buffer"):
      messagebox.showinfo(
          "Niedostępne",
          "Ta operacja jest dostępna tylko dla warstw wektorowych.",
      )
      return False
    return True

  def _require_raster(self, layer) -> bool:
      if not hasattr(layer, "array"):
          messagebox.showinfo(
              "Niedostępne",
              "Ta operacja jest dostępna tylko dla warstw rastrowych."
          )
          return False
      return True

  def _after_new_layer(self, layer):
    """Nowa warstwa jest już w stanie — zaznacz ją i pokaż na wykresie."""
    state.selected_layer = layer
    if self.on_layer_added:
      self.on_layer_added(layer)

  # --- Handlery przycisków ---

  def _handle_read_file(self):
    filepath = tf.read_file()
    if filepath and self.on_file_loaded:
      self.on_file_loaded(filepath)

  def _handle_remove_layer(self):
    if self.on_remove_layer:
      self.on_remove_layer()

  def _handle_reproject(self):
    layer = self._selected_layer()
    if not layer:
      return
    epsg = simpledialog.askinteger(
        "Reprojekcja", "Podaj EPSG (np. 4326):", parent=self
    )
    if epsg is None:
      return
    self._after_new_layer(tf.reproject(layer, epsg))

  def _handle_buffer(self):
    layer = self._selected_layer()
    if not layer or not self._require_vector(layer):
      return
    dist = simpledialog.askfloat("Bufor", "Podaj odległość:", parent=self)
    if dist is None:
      return
    self._after_new_layer(tf.buffer(layer, dist))

  def _handle_centroid(self):
    layer = self._selected_layer()
    if not layer or not self._require_vector(layer):
      return
    self._after_new_layer(tf.centroid(layer))

  def _handle_convex_hull(self):
    layer = self._selected_layer()
    if not layer or not self._require_vector(layer):
      return
    self._after_new_layer(tf.convex_hull(layer))

  def _handle_simplify(self):
    layer = self._selected_layer()
    if not layer or not self._require_vector(layer):
      return
    tolerance = simpledialog.askfloat(
        "Uproszczenie", "Podaj tolerancję:", parent=self
    )
    if tolerance is None:
      return
    self._after_new_layer(tf.simplify(layer, tolerance))

  def _handle_save(self):
    layer = self._selected_layer()
    if not layer:
      return
    path = tf.save(layer)
    if path:
      messagebox.showinfo("Zapisano", f"Zapisano warstwę do:\n{path}")

  def _handle_classify_rgb(self):
    layer = self._selected_layer()
    if not layer or not self._require_raster(layer):
      return
    self._after_new_layer(tf.classify_rgb(layer))

  def _handle_dem_median_filter(self):
    layer = self._selected_layer()
    if not layer or not self._require_raster(layer):
      return
    self._after_new_layer(tf.dem_median_filter(layer))

  def _handle_draw_profile(self):
    layer = self._selected_layer()
    if not layer or not self._require_raster(layer):
      return
    step = simpledialog.askfloat(
        "Profil wysokościowy", "Krok pomiarowy [metry]:", parent=self, minvalue=0.1
    )
    if step is None:
      return
    tf.draw_profile(layer, step)

  def _handle_display(self):
    layer = self._selected_layer()
    if not layer or self.on_display_layer is None:
      return
    self.on_display_layer()
