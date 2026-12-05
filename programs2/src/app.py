import tkinter as tk
from tkinter import ttk, messagebox

from src.layers import state
from src.widgets.info_panel import InfoPanel
from src.widgets.layers_list import LayersList
from src.widgets.plot_panel import PlotPanel, DisplayDialog
from src.widgets.toolbar import Toolbar


class MainWindow(tk.Tk):
    """Główne okno aplikacji.

    Układ okna:
        - góra:   pasek narzędzi (Toolbar),
        - środek: lista warstw po lewej (LayersList) + obszar treści po prawej,
        - dół:    pasek stanu (StatusBar).

    Każdy z komponentów jest tworzony w osobnej metodzie ``_build_*``,
    dzięki czemu łatwo modyfikować wygląd i zawartość okna.
    """

    def __init__(self, title: str = "Aplikacja GIS", geometry: str = "900x600"):
        super().__init__()
        self.title(title)
        self.geometry(geometry)

        # Wspólny, czytelny styl dla całego interfejsu (Windows + Linux).

        self._build_ui()

    def _build_ui(self):
        # Konfiguracja siatki głównego okna.
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)  # środkowy wiersz rozciąga się w pionie

        self._build_toolbar()
        self._build_main_area()
        self._build_status_bar()

    def _build_toolbar(self):
        self.toolbar = Toolbar(
            self,
            on_file_loaded=self._on_file_loaded,
            on_remove_layer=lambda: self.layers_list.delete_selected_layer(),
            on_layer_added=self._on_layer_added,
            on_display_layer=self._on_display_layer,
        )
        self.toolbar.grid(row=0, column=0, sticky="ew")

    def _on_layer_added(self, layer):
        """Nowa warstwa (np. po operacji) — zaznacz ją i pokaż na wykresie."""
        self.layers_list.select_layer(layer)

    def _build_main_area(self):
        self.main_area = ttk.Frame(self)
        self.main_area.grid(row=1, column=0, sticky="nsew")
        self.main_area.columnconfigure(1, weight=1)
        self.main_area.rowconfigure(0, weight=1)

        # Lewa kolumna: lista warstw (góra) + panel info (dół).
        self.left_panel = ttk.Frame(self.main_area)
        self.left_panel.grid(row=0, column=0, sticky="nsw")
        self.left_panel.columnconfigure(0, weight=1)
        self.left_panel.rowconfigure(0, weight=1)  # lista rozciąga się
        self.left_panel.rowconfigure(1, weight=0)  # info ma stałą wysokość

        # Lista warstw; zaznaczenie aktualizuje wykres i panel info.
        self.layers_list = LayersList(self.left_panel, on_select=self._on_select)
        self.layers_list.grid(row=0, column=0, sticky="nsew")

        # Panel informacji o warstwie pod listą.
        self.info_panel = InfoPanel(self.left_panel)
        self.info_panel.grid(row=1, column=0, sticky="ew")

        # Panel wykresu po prawej (wypełnia cały wolny obszar).
        self.plot_panel = PlotPanel(self.main_area)
        self.plot_panel.grid(row=0, column=1, sticky="nsew")

    def _on_select(self, layer):
        """Zaznaczenie warstwy aktualizuje wykres oraz panel informacji."""
        self.plot_panel.show_layer(layer)
        self.info_panel.show_layer(layer)

    def _on_display_layer(self):
        """Otwiera okno parametrów wyświetlania dla zaznaczonej warstwy."""
        layer = state.selected_layer
        if layer is None:
            messagebox.showinfo(
                "Brak warstwy", "Najpierw zaznacz warstwę na liście."
            )
            return
        DisplayDialog(
            self,
            layer,
            lambda: self.plot_panel.show_layer(layer),
        )

    def _build_status_bar(self):
        self.status_bar = ttk.Label(self, text="Gotowy", anchor=tk.W, padding=(5, 2))
        self.status_bar.grid(row=2, column=0, sticky="ew")

    def _on_file_loaded(self, filepath: str):
        """Callback wywoływany po wczytaniu pliku z paska narzędzi.

        Lista warstw odświeża się automatycznie (obserwator),
        tutaj aktualizujemy jedynie pasek stanu.
        """
        self.set_status(f"Wczytano: {filepath}")

    def set_status(self, text: str):
        """Publiczna metoda do aktualizacji tekstu na pasku stanu."""
        self.status_bar.config(text=text)
