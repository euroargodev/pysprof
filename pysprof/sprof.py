# sprof.py : sprof functions to open and call 
# the SProf Builder build method

from pathlib import Path

from argopy import ArgoFloat

# import needed to register af.sprof on ArgoFloat (side effect of the import)
import pysprof.accessors  # noqa: F401
from pysprof.sprof_builder import SProfBuilder

def sprof_api(gdac_root: Path | str,
               wmo: int,
               cyc: int | list[int] | None = None,
               descending: bool = True) -> SProfBuilder:
    """ Open and compute synthetic profiles from a local copy of gdac """

    # Open ArgoFloat object
    af = ArgoFloat(wmo, host=gdac_root)

    # Call and return af.sprof() : computes the synthetic profiles
    sprofs: SProfBuilder = af.sprof(cyc, descending)
    return sprofs


