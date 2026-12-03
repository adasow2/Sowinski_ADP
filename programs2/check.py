# %%
import whitebox

wbt = whitebox.WhiteboxTools()
# %%
path = r"C:\Users\sowin\Desktop\semsetr_5\geomorfometria\lab10\dane_zadanie_10\dane_zadanie_10"
wbt.set_working_dir(path)
wbt.set_verbose_mode(False)

dist = [5, 10, 30]
flat = [1,3,5]

for d in dist:
    for f in flat:
        wbt.geomorphons(
            dem="Wydmy_DEM_3m.tif",
            output=f"geomorfon_dist{d}_flat{f}.tif",
            threshold=f,
            search=d
        )
