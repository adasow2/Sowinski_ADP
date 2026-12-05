import tkinter as tk
from tkinter import ttk

from src.layers import state


class LayersList(ttk.Frame):
    def __init__(self, parent, title: str = "Warstwy", list_width: int = 40,
                 on_select=None, **kwargs):
        super().__init__(parent, padding=(5, 5), **kwargs)
        self.title = title
        self.list_width = list_width
        self.on_select = on_select
        self._build_ui()

        state.register_observer(self.refresh)
        self.refresh()

    def _build_ui(self):
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)  # listbox rozciąga się razem z ramką

        self.title_label = ttk.Label(
            self, text=self.title, anchor=tk.W, style="Heading.TLabel"
        )
        self.title_label.grid(row=0, column=0, sticky="ew", pady=(0, 4))

        self.listbox = tk.Listbox(
            self,
            font=("Segoe UI", 20),
            selectmode=tk.SINGLE,
            activestyle="dotbox",
            relief=tk.FLAT,
            highlightthickness=1,
            width=self.list_width,
        )
        scrollbar = ttk.Scrollbar(self, orient=tk.VERTICAL, command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=scrollbar.set)

        self.listbox.grid(row=1, column=0, sticky="nsew")
        scrollbar.grid(row=1, column=1, sticky="ns")

        # Powiązanie zaznaczenia z listą identyfikatorów warstw.
        self._layer_ids: list[int] = []
        self.listbox.bind("<<ListboxSelect>>", self._on_select)

    def _on_select(self, event=None):
        """Ustawia state.selected_layer na zaznaczony obiekt warstwy."""
        selection = self.listbox.curselection()
        if not selection:
            return
        index = selection[0]
        if 0 <= index < len(self._layer_ids):
            layer = state.layers_dict.get(self._layer_ids[index])
            state.selected_layer = layer
            if self.on_select:
                self.on_select(layer)

    def select_layer(self, layer):
        """Zaznacza podaną warstwę na liście (i aktualizuje wykres)."""
        if layer is None:
            self.listbox.selection_clear(0, tk.END)
            state.selected_layer = None
            if self.on_select:
                self.on_select(None)
            return
        try:
            index = self._layer_ids.index(layer.id)
        except ValueError:
            return
        self.listbox.selection_clear(0, tk.END)
        self.listbox.selection_set(index)
        self.listbox.see(index)
        state.selected_layer = layer
        if self.on_select:
            self.on_select(layer)

    def delete_selected_layer(self, event=None):
        """Usuwa aktualnie zaznaczoną warstwę ze stanu i odświeża listę."""
        selection = self.listbox.curselection()
        if not selection:
            return

        index = selection[0]
        if not (0 <= index < len(self._layer_ids)):
            return

        layer_id = self._layer_ids[index]
        removed_layer = state.layers_dict.pop(layer_id, None)
        if removed_layer is None:
            return

        # Jeśli usuwamy aktywną warstwę, przełącz na sąsiednią lub wyczyść.
        if state.selected_layer is removed_layer:
            remaining_ids = list(state.layers_dict.keys())
            if remaining_ids:
                next_idx = min(index, len(remaining_ids) - 1)
                state.selected_layer = state.layers_dict[remaining_ids[next_idx]]
            else:
                state.selected_layer = None

        # Powiadom obserwatorów (m.in. refresh listy) i zaktualizuj wykres.
        state.notify_observers()
        if self.on_select:
            self.on_select(state.selected_layer)

    def refresh(self):
        """Przebudowuje listę na podstawie aktualnej zawartości layers_dict."""
        self.listbox.delete(0, tk.END)
        self._layer_ids = list(state.layers_dict.keys())
        for layer_id in self._layer_ids:
            self.listbox.insert(tk.END, state.layers_dict[layer_id].name)

    def destroy(self):
        # Odrejestrowanie obserwatora przy zamykaniu komponentu.
        state.unregister_observer(self.refresh)
        super().destroy()
