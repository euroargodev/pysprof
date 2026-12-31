# cycle.py : one cycle (core + B files) and the computation of its synthetic profile

import json
import netCDF4
import numpy as np
import xarray as xr
from fnmatch import fnmatchcase
from importlib import resources
from argopy.utils.casting import cast_Argo_variable_type


class Cycle:
    """Object for one cycle of a float. It contains its core and B datasets, and its synthetic profile. TODO.

    Parameters
    ----------
    cycle_number : int
        Cycle number, ex: ``23``.
    direction : str
        ascending ``"A"`` or descending ``"D"``.
    ds_core_raw : xr.Dataset | None
        Core profile dataset, opened lazily, None if the cycle has no core file.
    ds_bgc_raw : xr.Dataset | None
        B profile dataset, opened lazily, None if the cycle has no B file.
    """

    def __init__(
        self,
        cycle_number: int,
        direction: str,
        ds_core_raw: xr.Dataset | None,
        ds_bgc_raw: xr.Dataset | None,
    ):
        # store inputs 
        self.cycle_number = cycle_number
        self.direction = direction
        self.ds_core_raw = ds_core_raw
        self.ds_bgc_raw = ds_bgc_raw

        self.ds_core : xr.Dataset | None = None
        self.ds_bgc : xr.Dataset | None = None
        self.bgcparams: xr.DataArray | None = None
        self.asort: list[int] | None = None
        self.S: xr.Dataset | None = None
        self.presaxis: np.ndarray | None = None
        self.presmerge: np.ndarray | None = None
        self.synth: netCDF4.Dataset | None = None

    def check_cycle_inputs(self) -> None:
        """Check the core and B datasets of the cycle before any computation. TODO.

        Raises
        ------
        ValueError
            If the inputs are not coherent, the cycle is lost.
        """
        raise NotImplementedError("check_cycle_inputs is not implemented yet")

    def _process_cycle(self, ds_meta: xr.Dataset, voff: dict[str, float]) -> netCDF4.Dataset:
        """Compute the synthetic profile of the cycle.

        Casts and loads the datasets of the cycle, checks them, then calls the steps
        of the computation in order. Each result is stored in ``self``.

        Parameters
        ----------
        ds_meta : xr.Dataset
            Meta dataset of the float.
        voff : dict[str, float]
            Vertical offset per parameter in millidbar.

        Returns
        -------
        netCDF4.Dataset
            Synthetic profile of the cycle, in Argo S format.
            see :meth:`prepare_synth_dataset`.

        Raises
        ------
        ValueError
            If the inputs are not coherent (see :meth:`check_cycle_inputs`) or if a
            step fails. The cycle is lost.

        Notes
        -----
        MATLAB equivalent: :matsprof:`mono:ARGO_simplified_profile:L1964-L3405`
        """

        # cast (argopy types) and load the datasets of this cycle only (opened lazily by af.sprof)
        if self.ds_core_raw is not None:
            self.ds_core = cast_Argo_variable_type(self.ds_core_raw).load()
        if self.ds_bgc_raw is not None:
            self.ds_bgc = cast_Argo_variable_type(self.ds_bgc_raw).load()

        # # TODO : check that the inputs have what the cycle needs
        # self.check_cycle_inputs()

        # identify the BGC params of each N_PROF
        self.bgcparams = self.id_param_to_work_on()

        # compute the N_PROF priority order
        self.asort = self.compute_nprof_priority_order(ds_meta)

        # merge the core and B datasets
        self.S = self.build_S_dataset()

        # build the BGC pressure axis
        self.presaxis = self.build_presaxis(voff)

        # build the full pressure axis (presaxis + high resolution T, S levels)
        self.presmerge = self.build_presmerge()

        # prepare the empty synthetic dataset
        self.synth = self.prepare_synth_dataset()

        # fill the synthetic dataset (self.synth filled in place)
        self.fill_synth(voff)

        # complete the synthetic dataset in Argo S format
        synth = self.format_synth_to_argo()
        self.synth = synth

        return synth

    def id_param_to_work_on(self) -> xr.DataArray:
        """Identify the BGC params of each N_PROF (N_PROF x BGC_PARAM).

        A param is kept if its name starts with a name of the whitelist, and is not
        excluded (see ``resources/bgc_parameters.json``).

        Returns
        -------
        xr.DataArray
            Boolean table N_PROF x BGC_PARAM, True where the param is in the N_PROF.
            ex::

                N_PROF\\BGC_PARAM   DOXY   NITRATE
                0                  False  False
                1                  True   False
                2                  True   True

        Notes
        -----
        MATLAB equivalent: :matsprof:`mono:ARGO_simplified_profile:L2276-L2298`
        """

        # the BGC params are read in the B file
        ds_bgc = self.ds_bgc
        if ds_bgc is None:
            raise ValueError("no B file for this cycle --> cycle lost")

        # read whitelist of params to keep and excluded params
        bgc_param_config = resources.files("pysprof") / "resources" / "bgc_parameters.json"
        bgc_param_json = json.loads(bgc_param_config.read_text())
        whitelist = bgc_param_json["bgc_parameters"]
        excluded = bgc_param_json["excluded"]

        # list parameters per n_prof
        bgc_params_per_nprof = []
        for idx in range(ds_bgc.sizes["N_PROF"]):

            # params of this nprof, first calibration only like MATLAB PARAMETER(:,:,1,i)
            parameters = ds_bgc.PARAMETER.isel(N_PROF=idx, N_CALIB=0).values
            station_parameters = ds_bgc.STATION_PARAMETERS.isel(N_PROF=idx).values

            # identify unique params for each nprof
            bgc_params = set([p.strip() for p in parameters])
            bgc_station_params = set([p.strip() for p in station_parameters])

            # union
            union = list(bgc_params.union(bgc_station_params))
            # remove empty, pres, temp and psal
            filtered = [p for p in union if p not in ["", "PRES", "TEMP", "PSAL"]]

            # keep fields matching the whitelist
            allowed = []
            for param in filtered:
                for pattern in whitelist:
                    if fnmatchcase(param, pattern):
                        allowed.append(param)
                        break

            # remove excluded params, ex: "DOXY_MED" matches "*_MED"
            kept = []
            for param in allowed:
                is_excluded = False
                for pattern in excluded:
                    if fnmatchcase(param, pattern):
                        is_excluded = True
                        break
                if not is_excluded:
                    kept.append(param)

            bgc_params_per_nprof.append(sorted(kept))

        # unique BGC params of the cycle, sorted
        uniq_bgc_params = []
        for params in bgc_params_per_nprof:
            uniq_bgc_params.extend(params)
        uniq_bgc_params = sorted(set(uniq_bgc_params))

        # one row per N_PROF, one column per param, True if the param is in the N_PROF
        data = np.zeros((len(bgc_params_per_nprof), len(uniq_bgc_params)), dtype=bool)
        for row, params in enumerate(bgc_params_per_nprof):
            for col, param in enumerate(uniq_bgc_params):
                data[row, col] = param in params

        # create Data Array consequently
        bgcparams = xr.DataArray(
            data=data,
            dims=("N_PROF", "BGC_PARAM"),
            coords={"BGC_PARAM": uniq_bgc_params},
        )

        return bgcparams

    def compute_nprof_priority_order(self, ds_meta: xr.Dataset) -> list[int]:
        """Compute the N_PROF priority order, from the sensors of the meta. TODO."""
        raise NotImplementedError("compute_nprof_priority_order is not implemented yet")

    def build_S_dataset(self) -> xr.Dataset:
        """Merge the core and B datasets in one dataset S. TODO."""
        raise NotImplementedError("build_S_dataset is not implemented yet")

    def build_presaxis(self, voff: dict[str, float]) -> np.ndarray:
        """Build the synthetic pressure axis of the BGC params in millidbar. TODO."""
        raise NotImplementedError("build_presaxis is not implemented yet")

    def build_presmerge(self) -> np.ndarray:
        """Build the full pressure axis: presaxis + high resolution T, S levels. TODO."""
        raise NotImplementedError("build_presmerge is not implemented yet")

    def prepare_synth_dataset(self) -> netCDF4.Dataset:
        """Create the empty synthetic netCDF4 dataset on the full pressure axis. TODO.
        """
        raise NotImplementedError("prepare_synth_dataset is not implemented yet")

    def fill_synth(self, voff: dict[str, float]) -> None:
        """Fill the synthetic dataset (``self.synth``, in place). TODO."""
        raise NotImplementedError("fill_synth is not implemented yet")

    def format_synth_to_argo(self) -> netCDF4.Dataset:
        """Complete the synthetic dataset in Argo S format (metadata of the raw files). TODO."""
        raise NotImplementedError("format_synth_to_argo is not implemented yet")
