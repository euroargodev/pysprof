# sprof builders object definition 


import warnings

import netCDF4
import xarray as xr

from pysprof.cycle import Cycle
from pysprof.file_selection import internal_to_argopy_key


class SProfBuilder:
    """Builder of the synthetic profiles of one float, all cycles.

    Receives the meta dataset and the profile datasets of the float, already
    selected (by ``af.sprof``). Everything it receives is meant to be processed.
    The builder checks that its inputs have what it needs (:meth:`check_meta`).
    Use :meth:`run` to build and process in one call.

    Parameters
    ----------
    meta : xr.Dataset
        Meta dataset of the float
    cycle_datasets : dict
        Profile datasets of the float, grouped by cycle and direction,
        ``{(cyc, direction): {"core": ds | None, "b": ds | None}}``,
        ex: ``{(1, "A"): {"core": None, "b": ds}, (23, "D"): {"core": ds, "b": ds}}``.
        Direction is ``"A"`` (ascending) or ``"D"`` (descending).

    Attributes
    ----------
    ds_meta : xr.Dataset
        Meta dataset of the float (input ``meta``).
    cycle_datasets : dict
        Profile datasets of the float (input ``cycle_datasets``).
    voff : dict[str, float] | None
        Vertical offset per parameter in millidbar. None until computed by
        ``compute_offset_by_parameter``.
    monodata : dict[str, netCDF4.Dataset] | None
        Final synthetic dataset of each cycle.
        Keys as argopy S files,
        ex: ``{"S1": ds, "S1D": ds, ..., "S23": ds}``. TODO: filled by the
        processing of the cycles.
    multidata : netCDF4.Dataset | None
        Multi-cycle dataset. TODO: built by ``concat``.

    Raises
    ------
    ValueError
        If the meta has no ``PARAMETER`` field (see :meth:`check_meta`).

    Notes
    -----
    Current state: the builder only stores its inputs. TODO: processing of the
    cycles (``_process``), vertical offsets, ``concat`` and export.
    """

    def __init__(self, 
                 meta: xr.Dataset, 
                 cycle_datasets: dict
                 ):
        # store inputs
        self.ds_meta = meta
        self.cycle_datasets = cycle_datasets

        # initialize attributes
        # vertical offset per parameter : None until _process computes it
        self.voff: dict[str, float] | None = None
        # final synthetic dataset of each cycle, keys as argopy S files
        # ex : {"S1": ds, "S1D": ds, "S2": ds, ..., "S23": ds}
        self.monodata: dict[str, netCDF4.Dataset] | None = None
        self.multidata: netCDF4.Dataset | None = None

        # check that the inputs have what the builder needs
        self.check_meta()

    def check_meta(self) -> None:
        """Check that the meta dataset has the fields needed by the builder.

        Raises
        ------
        ValueError
            If the meta has no ``PARAMETER`` field. The whole float is abandoned.

        Notes
        -----
        Not checked here by MATLAB: ``PARAMETER`` is read without condition for each cycle,
        so every cycle fails and no S-profile is produced
        :matsprof:`mono:ARGO_simplified_profile:L2816`
        """
        if "PARAMETER" not in self.ds_meta:
            raise ValueError("meta file does not contain PARAMETER --> abort all float process")

    @classmethod
    def run(cls, meta: xr.Dataset, cycle_datasets: dict) -> "SProfBuilder":
        """Build the SProfBuilder and process all cycles."""
        builder = cls(meta, cycle_datasets)
        # execute the process of all files
        builder._process()
        return builder

    def compute_offset_by_parameter(self,) -> dict[str, float]:
        """Vertical offset per parameter in millidbar. TODO."""
        raise NotImplementedError("compute_offset_by_parameter is not implemented yet")
    
    def _process(self) -> None:
        """Process the cycles through a loop and fill ``monodata``.

        If a cycle fails, it is lost with a warning and the other cycles are processed. 
        No ``Cycle`` object is kept, only its result, store in monodata.

        Notes
        -----
        MATLAB equivalent: loop over the cycles :matsprof:`mono:process_one_float:L276-L317`,
        error of one cycle caught :matsprof:`mono:process_prof_data:L1040-L1046`
        """
        # vertical offset per parameter, same for all cycles
        # local variable : sure to be a dict when given to the cycles
        voff = self.compute_offset_by_parameter()
        self.voff = voff

        # Loop over each cycle
        self.monodata = {}
        for (cycle_number, direction), ds in self.cycle_datasets.items():
            try:
                # build the cycle 
                cycle = Cycle(cycle_number, direction, ds["core"], ds["b"])
                # compute synthetic profile
                ds_cycle = cycle._process_cycle(self.ds_meta, voff)
            except ValueError as err:
                # cycle lost, the other cycles are processed 
                message = f"cycle {cycle_number}{direction}: {err}, not processed"
                warnings.warn(message, stacklevel=2)
                continue

            # store the result, key as argopy S files (ex : (23, "D") --> "S23D")
            self.monodata[internal_to_argopy_key(cycle_number, direction, "s")] = ds_cycle   
        
    def concat(self) -> netCDF4.Dataset:
        """Concatenate the datasets of ``monodata`` into ``multidata``. TODO."""
        raise NotImplementedError("concat is not implemented yet")

    @staticmethod
    def export_to_netcdf(ds: netCDF4.Dataset, path: str) -> None:
        """Write any netCDF4 dataset to a netCDF file at ``path``. TODO."""
        raise NotImplementedError("export_to_netcdf is not implemented yet")
