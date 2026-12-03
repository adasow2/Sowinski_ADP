import tkinter as tk
from tkinter import ttk, messagebox

from src.layers import state
from src.processing.reproject import reproject


class ProcessingWindow(tk.Toplevel):
    def __init__(self, parent, get_selected_layer_id):
        super().__init__(parent)
        self.title("Processing")
        self.geometry("300x400")
        self.resizable(False, True)

        self.get_selected_layer_id = get_selected_layer_id

        self._build_ui()

    def _build_ui(self):
        main_frame = ttk.Frame(self, padding=10)
        main_frame.pack(fill="both", expand=True)

        ttk.Label(main_frame, text="Funkcje przetwarzania", font=("", 11, "bold")).pack(
            anchor="w", pady=(0, 10)
        )

        self.layer_info = ttk.Label(main_frame, text="Brak wybranej warstwy", foreground="gray")
        self.layer_info.pack(anchor="w", pady=(0, 10))

        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill="x", pady=5)

        self.reproject_btn = ttk.Button(
            btn_frame,
            text="Reprojektuj (zmiana EPSG)",
            command=self._on_reproject,
            state="disabled",
        )
        self.reproject_btn.pack(fill="x", pady=2)

        self.refresh_selection()

    def refresh_selection(self):
        layer_id = self.get_selected_layer_id()
        if layer_id is not None:
            row = state.layers_table.loc[state.layers_table["id"] == layer_id]
            if not row.empty:
                name = row.iloc[0]["nazwa"]
                crs = row.iloc[0]["crs"]
                self.layer_info.config(text=f"Wybrana: {name}\nCRS: {crs}", foreground="black")
                self.reproject_btn.config(state="normal")
                return

        self.layer_info.config(text="Brak wybranej warstwy", foreground="gray")
        self.reproject_btn.config(state="disabled")

    def _on_reproject(self):
        layer_id = self.get_selected_layer_id()
        if layer_id is None:
            messagebox.showwarning("Uwaga", "Najpierw wybierz warstwę z tabeli")
            return
        reproject(layer_id)
        self.refresh_selection()