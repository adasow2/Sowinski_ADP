from collections.abc import Callable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from src.layers.raster import RasterLayer
    from src.layers.vector import VectorLayer

layer_id: int = 0
layers_dict: dict[int, "RasterLayer | VectorLayer"] = {}

# Aktualnie zaznaczona warstwa (obiekt RasterLayer / VectorLayer) lub None.
selected_layer: "RasterLayer | VectorLayer | None" = None

# Rejestr obserwatorów powiadamianych o każdej zmianie w layers_dict.
# Dzięki temu warstwy GUI (np. lista warstw) mogą odświeżać się automatycznie.
_observers: list[Callable[[], None]] = []


def register_observer(callback: Callable[[], None]) -> None:
    """Rejestruje funkcję wywoływaną po każdej zmianie zawartości layers_dict."""
    if callback not in _observers:
        _observers.append(callback)


def unregister_observer(callback: Callable[[], None]) -> None:
    """Usuwa wcześniej zarejestrowaną funkcję obserwującą."""
    if callback in _observers:
        _observers.remove(callback)


def notify_observers() -> None:
    """Powiadamia wszystkich obserwatorów o zmianie stanu warstw."""
    for callback in list(_observers):
        callback()