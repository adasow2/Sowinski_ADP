import numpy as np
import matplotlib.pyplot as plt
from dataclasses import dataclass

@dataclass
class RasterPlot:
    array: np.ndarray

    def default_plot(self, ax=None):
        plot_arr = self.array.copy()
        plot_arr = plot_arr / plot_arr.max() * 255
        plot_arr = plot_arr.astype(np.uint8)

        if ax is not None:
            ax.imshow(plot_arr)
            ax.axis("off")
        else:
            plt.imshow(plot_arr)
            plt.axis("off")
