"""ECORESOLVE research package.

Modules are added only when they hold tested code (see CLAUDE.md: no empty scaffolding).
"""
import os as _os
from importlib.util import find_spec as _find_spec
from pathlib import Path as _Path

__version__ = "0.0.1"


def _use_bundled_geodata() -> None:
    """Point PROJ/GDAL at rasterio's bundled data.

    On the development machine PROJ_LIB/GDAL_DATA point at a PostGIS installation whose proj.db is
    older than the PROJ bundled with rasterio, which breaks every CRS lookup. The bundled copies
    keep the pipeline self-contained and reproducible.
    """
    spec = _find_spec("rasterio")
    if spec is None or not spec.submodule_search_locations:
        return
    base = _Path(list(spec.submodule_search_locations)[0])
    if (base / "proj_data").is_dir():
        _os.environ["PROJ_DATA"] = str(base / "proj_data")
        _os.environ["PROJ_LIB"] = str(base / "proj_data")
    if (base / "gdal_data").is_dir():
        _os.environ["GDAL_DATA"] = str(base / "gdal_data")


_use_bundled_geodata()
