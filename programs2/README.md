# Menedżer Warstw GIS — dokumentacja i instrukcja

Aplikacja w `tkinter` do wczytywania i przeglądania warstw rastrowych
i wektorowych. Główna siła projektu to prosty, łatwy w edycji podział na
komponenty oraz automatyczne odświeżanie listy warstw.

## Uruchomienie

Wymagane środowisko conda `gis_analysis` (zawiera `rasterio`, `geopandas`,
`numpy`, `pandas`).

```bash
conda activate gis_analysis
cd programs2
python main.py
```

## Struktura plików

```
programs2/
├── main.py                     # punkt wejścia (tworzy MainWindow i uruchamia pętlę)
└── src/
    ├── app.py                  # MainWindow — główne okno aplikacji
    ├── theme.py                # wspólny motyw/font (czytelny na Windows i Linux)
    ├── layers/
    │   ├── state.py            # globalny stan: layers_dict + mechanizm obserwatorów
    │   ├── raster.py           # RasterLayer (tworzy warstwę rastrową)
    │   └── vector.py           # VectorLayer (tworzy warstwę wektorową)
    └── widgets/
        ├── toolbar.py          # Toolbar — pasek narzędzi (góra okna)
        ├── toolbar_functions.py# ToolbarFunctions — logika wczytywania plików
        ├── layers_list.py      # LayersList — lista warstw (lewa strona okna)
        ├── info_panel.py       # InfoPanel — informacje o warstwie (pod listą)
        └── plot_panel.py       # PlotPanel — wykres matplotlib (prawy panel)
```

## Architektura klas

### `MainWindow` (`src/app.py`)

Główne okno aplikacji (dziedziczy po `tk.Tk`). Odpowiada za układ:

```
┌─────────────────────────────────────────────┐
│ Toolbar (góra)                              │
├──────────────┬──────────────────────────────┤
│ LayersList   │                              │
├──────────────┤  PlotPanel (prawo)           │
│ InfoPanel    │                              │
├──────────────┴──────────────────────────────┤
│ Pasek stanu (dół)                           │
└─────────────────────────────────────────────┘
```

Budowa okna jest podzielona na metody `_build_toolbar`, `_build_main_area`,
`_build_status_bar` — każda odpowiada za jeden fragment, więc zmiana układu
lub dodanie panelu to edycja jednej metody.

### `LayersList` (`src/widgets/layers_list.py`)

Lista warstw umieszczona po lewej stronie. Pokazuje nazwy warstw z
`state.layers_dict`. Odświeża się **automatycznie** po dodaniu pliku dzięki
mechanizmowi obserwatorów (patrz niżej). Metoda `refresh()` przebudowuje
listę, a `destroy()` wyrejestrowuje obserwatora.

### `Toolbar` (`src/widgets/toolbar.py`)

Pasek narzędzi na górze okna. Przyciski są zdefiniowane deklaratywnie w
metodzie `_buttons()` jako lista słowników `{text, command}`. Aby dodać
narzędzie, dopisz jeden wpis do tej listy.

### `ToolbarFunctions` (`src/widgets/toolbar_functions.py`)

Statyczna logika wczytywania pliku. `read_file()` otwiera okno dialogowe,
rozpoznaje format (`.shp/.gpkg/.geojson` → warstwa wektorowa,
`.tif/.tiff` → warstwa rastrowa) i tworzy odpowiedni obiekt warstwy.

Operacje na warstwach (delegują do metod warstw, zwracają nową warstwę,
która sama rejestruje się w `state.layers_dict`):

- `reproject(layer, epsg)` — `RasterLayer.transform(epsg, nearest)` /
  `VectorLayer.transform(epsg)`,
- `buffer(layer, dist)` — `VectorLayer.buffer(dist)`,
- `centroid(layer)` — `VectorLayer.centroid()`,
- `convex_hull(layer)` — `VectorLayer.convex_hull()`,
- `simplify(layer, tolerance)` — `VectorLayer.simplify(tolerance)`,
- `save(layer)` — `layer.save(path)` (zapis do wybranego pliku).

### Przyciski toolbaru

`Toolbar` (`src/widgets/toolbar.py`) definiuje przyciski deklaratywnie
w `_buttons()`. Dostępne operacje na zaznaczonej warstwie:

| Przycisk | Działanie | Typ warstwy |
|---|---|---|
| Wczytaj Plik | wczytanie pliku | raster / wektor |
| Usuń warstwę | usunięcie z listy | raster / wektor |
| Reprojectuj | reprojekcja do EPSG | raster / wektor |
| Bufor | bufor o podanej odległości | wektor |
| Centroid | centroidy geometrii | wektor |
| Convex Hull | powłoka wypukła | wektor |
| Uprość | uproszczenie (tolerancja) | wektor |
| Klasyfikacja RGB | klasyfikacja 3-kanałowego rastra (argmax + 1) | raster |
| Zapisz | zapis do pliku | raster / wektor |

Po każdej operacji nowa warstwa jest zaznaczana na liście i pokazywana na
wykresie (callback `on_layer_added` → `LayersList.select_layer`).

### `InfoPanel` (`src/widgets/info_panel.py`)

Panel pod listą warstw (lewa kolumna). Wyświetla dane z `layer.info`
(słownik) w tabeli `ttk.Treeview` (klucz → wartość).

- `show_layer(layer)` — wypełnia tabelę; dla `None` czyści.
- Aktualizacja **po zaznaczeniu warstwy** (wspólny callback `on_select`
  w `MainWindow`, który woła `PlotPanel.show_layer` i `InfoPanel.show_layer`).
- Dla warstw wektorowych widoczny jest przycisk **„Pokaż tabelę atrybutów”**,
  który otwiera okno z tabelą GeoDataFrame (kolumny + wiersze, przewijanie).

### `PlotPanel` (`src/widgets/plot_panel.py`)

Wykres matplotlib osadzony w prawym panelu okna. Zajmuje cały wolny obszar
i zawiera pasek nawigacji (zoom, pan, zapis).

- `show_layer(layer)` — rysuje zaznaczoną warstwę (`RasterLayer` lub
  `VectorLayer`); dla `None` czyści wykres.
- Warstwa rastrowa jest normalizowana i wyświetlana przez `imshow`,
  wektorowa przez `gdf.plot()`.
- Aktualizacja następuje **po zaznaczeniu elementu na liście** — `LayersList`
  wywołuje przekazany callback `on_select`, którym jest `PlotPanel.show_layer`.

### Usuwanie warstwy

Przycisk **„Usuń warstwę”** na toolbarze wywołuje
`LayersList.delete_selected_layer()` (przez callback `on_remove_layer`
w `MainWindow`). Metoda:

- usuwa zaznaczony obiekt z `state.layers_dict`,
- jeśli usuwana była aktywna warstwa, przełącza `state.selected_layer` na
  sąsiednią (lub `None`, gdy lista pusta),
- powiadamia obserwatorów (odświeżenie listy) i aktualizuje wykres.

## Automatyczne odświeżanie listy (obserwatorzy)

Aby lista warstw aktualizowała się bez ręcznego odświeżania, `state.py`
zawiera prosty rejestr obserwatorów:

- `register_observer(callback)` — dodaje funkcję do rejestru,
- `unregister_observer(callback)` — usuwa funkcję,
- `notify_observers()` — wywołuje wszystkich obserwatorów.

`RasterLayer.__post_init__` i `VectorLayer.__post_init__` po dodaniu warstwy
do `layers_dict` wywołują `state.notify_observers()`. `LayersList` rejestruje
swoją metodę `refresh` jako obserwatora, więc każda nowa warstwa (np. po
wczytaniu pliku z toolbarze) automatycznie pojawia się na liście.

## Jak korzystać z kodu

### Uruchomienie aplikacji

```python
from src.app import MainWindow

app = MainWindow(title="Moja Aplikacja", geometry="900x600")
app.mainloop()
```

### Wczytanie warstwy z kodu

```python
from src.layers.raster import RasterLayer
from src.layers.vector import VectorLayer

raster = RasterLayer.read_raster("sciezka/do/pliku.tif")
vector = VectorLayer.read_vector("sciezka/do/pliku.gpkg", name="granice")
```

Po utworzeniu warstwy lista w `MainWindow` odświeży się samoczynnie.

### Dodanie własnego przycisku do toolbaru

W `src/widgets/toolbar.py` dopisz wpis do listy zwracanej przez `_buttons()`:

```python
def _buttons(self):
    return [
        {"text": "Wczytaj Plik", "command": self._handle_read_file},
        {"text": "Zapisz", "command": self._handle_save},  # nowy przycisk
    ]
```

### Zmiana układu okna

Edytuj metody `_build_*` w `src/app.py`. Przykład dodania panelu po prawej:

```python
def _build_main_area(self):
    ...
    self.right_panel = ttk.Frame(self.main_area)
    self.right_panel.grid(row=0, column=2, sticky="nsew")
```

### Własny komponent reagujący na zmiany warstw

```python
from src.layers import state

def on_layers_changed():
    print("Warstwy:", list(state.layers_dict.keys()))

state.register_observer(on_layers_changed)
# ... po zakończeniu pracy:
state.unregister_observer(on_layers_changed)
```

## Testy

Test funkcjonalny (bez `mainloop`) weryfikujący automatyczne odświeżanie:

```bash
conda run -n gis_analysis python -c "
import tkinter as tk
from src.app import MainWindow
from src.layers.state import layers_dict
from src.layers.raster import RasterLayer

app = MainWindow()
print('przed:', app.layers_list.listbox.get(0, tk.END))
RasterLayer.read_raster('sciezka/do/pliku.tif')
app.update_idletasks()
print('po:', app.layers_list.listbox.get(0, tk.END))
app.destroy()
"
```