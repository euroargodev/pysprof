"""pysprof: Argo synthetic profile (S-PROF) generator, Python port of matsprof."""

from importlib.metadata import version

import pysprof.accessors  # noqa: F401  (register af.sprof on ArgoFloat)
from pysprof.sprof import sprof_api

__version__ = version("pysprof")
__all__ = ["sprof_api"]  # public API (to add later: to_netcdf, ...)
