from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.layers.raster import RasterLayer
    from src.layers.vector import VectorLayer
layer_id: int = 0
layers_dict: dict[int, RasterLayer | VectorLayer] = {}
