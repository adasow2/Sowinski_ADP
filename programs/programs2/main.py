import tkinter as tk
from pathlib import Path
from tkinter import font

from src.app import MainWindow
from src.layers.raster import RasterLayer as rl
from src.layers.vector import VectorLayer as vl

data_path = Path(__file__).parent.resolve() / 'test_files'
vl.read_vector(str(data_path / "el_paso_2019_socio_cz1.gpkg"))
vl.read_vector(str(data_path / "el_paso_2019_przestepstwo.gpkg"))
rl.read_raster(str(data_path / "DEM_kotlina_klodzka.tif"))
rl.read_raster(str(data_path / "olsztyn_rgb.tif"))
rl.read_raster(str(data_path / "DEM_kotlina_klodzka_clipped.tif"))



def set_app_font_size(root: tk.Tk, size: int = 20):
    for name in ("TkDefaultFont", "TkTextFont", "TkMenuFont", "TkHeadingFont"):
        if name in font.nametofont("TkDefaultFont").__class__.__dict__ or True:
            try:
                f = font.nametofont(name)
                f.configure(size=size)
            except tk.TclError:
                pass

def main():
    app = MainWindow(title="KUGIS")
    set_app_font_size(app)

    app.mainloop()

main()
