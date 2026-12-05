"""Panel informacyjny o warstwie (umieszczony pod listą warstw).

Wyświetla dane z ``layer.info`` (słownik) w formie tabeli oraz — dla warstw
wektorowych — przycisk otwierający tabelę atrybutów (GeoDataFrame).
"""

import tkinter as tk
from tkinter import ttk


class InfoPanel(ttk.Frame):
    """Tabela z informacjami o zaznaczonej warstwie."""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, padding=(5, 5), **kwargs)
        self._layer = None
        self._build_ui()

    def _build_ui(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        self.title_label = ttk.Label(
            self, text="Informacje o warstwie", anchor=tk.W,
            style="Heading.TLabel",
        )
        self.title_label.grid(row=0, column=0, sticky="ew", pady=(0, 4))

        style = ttk.Style(self)
        style.configure("Info.Treeview", rowheight=30)

        # Tabela klucz -> wartość.
        self.tree = ttk.Treeview(
            self,
            columns=("key", "value"),
            show="headings",
            height=14,
            style="Info.Treeview",
        )
        self.tree.heading("key", text="Parametr")
        self.tree.heading("value", text="Wartość")
        self.tree.column("key", width=140, anchor=tk.W)
        self.tree.column("value", width=160, anchor=tk.W)

        vsb = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.grid(row=1, column=0, sticky="nsew")
        vsb.grid(row=1, column=1, sticky="ns")

        # Przycisk tabeli atrybutów (widoczny tylko dla wektorów).
        self.attr_button = ttk.Button(
            self, text="Pokaż tabelę atrybutów", command=self._show_attribute_table
        )
        self.attr_button.grid(row=2, column=0, sticky="ew", pady=(4, 0))

    def show_layer(self, layer):
        """Wypełnia tabelę danymi z ``layer.info`` (lub czyści, gdy ``None``)."""
        self._layer = layer
        self.tree.delete(*self.tree.get_children())

        if layer is None:
            self.attr_button.grid_remove()
            return

        info = getattr(layer, "info", {}) or {}
        for key, value in info.items():
            self.tree.insert("", tk.END, values=(key, value))

        # Przycisk atrybutów tylko dla warstw wektorowych.
        if hasattr(layer, "gdf"):
            self.attr_button.grid()
        else:
            self.attr_button.grid_remove()

    def _show_attribute_table(self):
        """Otwiera okno z tabelą atrybutów wektora (GeoDataFrame)."""
        layer = self._layer
        if layer is None or not hasattr(layer, "gdf"):
            return

        gdf = layer.gdf
        columns = [str(c) for c in gdf.columns]

        window = tk.Toplevel(self)
        window.title(f"Atrybuty: {layer.name}")
        window.geometry("800x400")

        frame = ttk.Frame(window)
        frame.pack(fill=tk.BOTH, expand=True)
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)

        style = ttk.Style(self)
        style.configure("Info.Treeview", rowheight=30)

        tree = ttk.Treeview(frame, columns=columns, show="headings", style = "Info.Treeview")
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=120, anchor=tk.W)

        vsb = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=tree.yview)
        hsb = ttk.Scrollbar(frame, orient=tk.HORIZONTAL, command=tree.xview)
        tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        for _, row in gdf.iterrows():
            values = [self._cell(row[col]) for col in gdf.columns]
            tree.insert("", tk.END, values=values)

    @staticmethod
    def _cell(value) -> str:
        """Bezpiecznie zamienia wartość komórki na tekst."""
        try:
            return str(value)
        except Exception:
            return ""
