# accessor file register for argopy library

import xarray as xr
from argopy import ArgoFloat
from argopy.stores.float.extensions import register_ArgoFloat_extension, ArgoFloatExtension
from pysprof.sprof_builder import SProfBuilder
from pysprof.file_selection import (
    normalize_cyc,
    parse_key,
    filter_profiles,
    warn_missing_b_files,
)



# register on ArgoFloat : af.sprof(cyc, descending)
@register_ArgoFloat_extension("sprof", ArgoFloat)
class SProfExtension(ArgoFloatExtension):
    """
    ...
    """

    def __call__(self, cyc: int | str | list | None = None, descending: bool = True) -> SProfBuilder:
        """
        ...
        Notes
        -----
        MATLAB equivalent:
    
        - meta file existence, float abandoned:
            :matsprof:`mono:process_one_float:L249-L253`
        - meta file read, cycle abandoned (``synthfull = []``):
            :matsprof:`mono:ARGO_simplified_profile:L2449-L2484`
        """
        # the ArgoFloat instance (given by argopy)
        af = self._obj


        # MANDATORY : test meta file existence
        try:
            ds_meta = af.dataset("meta")
        except ValueError as err:
            raise FileNotFoundError("meta file not found --> " \
            "abort all float process") from err

        # MANDATORY : PARAMETER field must be in meta file
        if "PARAMETER" not in ds_meta:
            raise ValueError("meta file does not contain PARAMETER --> abort all float process")


        # make cyc a list of int (None = all cycles)
        cyc = normalize_cyc(cyc)

        # read available profiles and keep only the files to process
        # ex : {3: path, "3D": path, "B3": path, "S3": path}, cyc=[3], descending=False
        #      --> {3: path, "B3": path}
        available = af.ls_profiles()
        filtered = filter_profiles(available, cyc, descending)

        # open the files and group them by cycle and direction
        # ex : {(23, "A"): {"core": ds, "b": ds}, (1, "A"): {"core": None, "b": ds}, ...}
        profiles: dict[tuple[int, str], dict[str, xr.Dataset | None]] = {}
        for key in filtered:
            cycle_number, direction, kind = parse_key(key)

            # first file seen for this cycle and direction : create its entry, no file yet
            group = (cycle_number, direction)
            if group not in profiles:
                profiles[group] = {"core": None, "b": None}

            # open the file and store its dataset (core or b)
            profiles[group][kind] = af.open_profile(key)

        # warn for each cycle without B file of a BGC float (core only is used)
        warn_missing_b_files(profiles)

        # FROM HERE : files are SELECTED, OPENED and CHECKED. af is no longer used.
        # everything given to SProfBuilder is meant to be processed
        # build and process all cycles
        return SProfBuilder.run(ds_meta, profiles)
