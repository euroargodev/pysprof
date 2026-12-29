# accessor file register for argopy library

import xarray as xr
from argopy import ArgoFloat
from argopy.stores.float.extensions import register_ArgoFloat_extension, ArgoFloatExtension
from pysprof.sprof_builder import SProfBuilder
from pysprof.file_selection import (
    normalize_cyc,
    argopy_key_to_internal,
    filter_profiles,
    warn_missing_b_files,
)



# register on ArgoFloat : af.sprof(cyc, descending)
@register_ArgoFloat_extension("sprof", ArgoFloat)
class SProfExtension(ArgoFloatExtension):
    """Argopy extension that computes the synthetic profiles of a float: ``af.sprof()``.

    Registered on :class:`argopy.ArgoFloat` under the name ``sprof`` when
    ``pysprof.accessors`` is imported. argopy gives the float to the extension as ``self._obj``.

    See :meth:`__call__`.

    Examples
    --------
    >>> import pysprof.accessors  # register af.sprof
    >>> from argopy import ArgoFloat
    >>> af = ArgoFloat(6901580, host="/path/to/gdac")
    >>> sprofs = af.sprof()                          # all cycles
    >>> sprofs = af.sprof(cyc=[1, 2], descending=False)
    """

    def __call__(self, cyc: int | str | list | None = None, descending: bool = True) -> SProfBuilder:
        """Compute the synthetic profiles of the float from ArgoFloat object.

        Steps: 
            check the meta file, 
            select the core and B profile files to process,
            open them (argopy cast), 
            group them by cycle and direction, 
            build and process all cycles with :class:`~pysprof.sprof_builder.SProfBuilder`.

        Parameters
        ----------
        cyc : int | str | list | None, default None
            Cycles to process, ex: ``3``, ``"3"``, ``[1, 2]``. None means all cycles.
        descending : bool, default True
            If False, descending profiles are not processed.

        Returns
        -------
        SProfBuilder
            Built and processed, synthetic profiles in ``monodata``.

        Raises
        ------
        FileNotFoundError
            If the float has no meta file, or no core and B profile file to process
            (see :func:`~pysprof.file_selection.filter_profiles`).
            The whole float is abandoned.
        ValueError
            If the meta file has no ``PARAMETER`` field, the whole float is abandoned
            (see :meth:`~pysprof.sprof_builder.SProfBuilder.check_meta`).
            If a value of ``cyc`` cannot be read as an int
            (see :func:`~pysprof.file_selection.normalize_cyc`).

        Warns
        -----
        UserWarning
            For each requested cycle without any core or B file
            (see :func:`~pysprof.file_selection.check_requested_cycles`).
        UserWarning
            For each core-only cycle of a BGC float
            (see :func:`~pysprof.file_selection.warn_missing_b_files`).

        Notes
        -----
        MATLAB equivalent:

        - meta file existence, float abandoned:
          :matsprof:`mono:process_one_float:L249-L253`
        - meta file read, cycle abandoned (``synthfull = []``):
          :matsprof:`mono:ARGO_simplified_profile:L2449-L2484`
        - profile files listing (core and B, S ignored):
          see :func:`~pysprof.file_selection.filter_profiles`
        """
        # the ArgoFloat instance (given by argopy)
        af = self._obj


        # MANDATORY : test meta file existence
        try:
            ds_meta = af.dataset("meta")
        except ValueError as err:
            raise FileNotFoundError("meta file not found --> " \
            "abort all float process") from err


        # make cyc a list of int (None = all cycles)
        cyc = normalize_cyc(cyc)

        # read available profiles and keep only the files to process
        # ex : {3: path, "3D": path, "B3": path, "S3": path}, cyc=[3], descending=False
        #      --> {3: path, "B3": path}
        available = af.ls_profiles()
        filtered = filter_profiles(available, cyc, descending)

        # open the files and group them by cycle and direction
        # ex : {(23, "A"): {"core": ds, "b": ds}, (1, "A"): {"core": None, "b": ds}, ...}
        cycle_datasets: dict[tuple[int, str], dict[str, xr.Dataset | None]] = {}
        for key in filtered:
            cycle_number, direction, kind = argopy_key_to_internal(key)

            # first file seen for this cycle and direction : create its entry, no file yet
            group = (cycle_number, direction)
            if group not in cycle_datasets:
                cycle_datasets[group] = {"core": None, "b": None}

            # open the file and store its dataset (core or b)
            cycle_datasets[group][kind] = af.open_profile(key)

        # warn for each cycle without B file of a BGC float (core only is used)
        warn_missing_b_files(cycle_datasets)

        # FROM HERE : files are SELECTED, OPENED and CHECKED. af is no longer used.
        # everything given to SProfBuilder is meant to be processed
        # build and process all cycles
        return SProfBuilder.run(ds_meta, cycle_datasets)
