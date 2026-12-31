# cycle.py : one cycle (core + B files) and the computation of its synthetic profile

import json
import warnings
import netCDF4
import numpy as np
import xarray as xr
from fnmatch import fnmatchcase
from importlib import resources
from argopy.utils.casting import cast_Argo_variable_type
from argopy.utils.mappers import map_vars_to_dict

from pysprof.utils import convert_dbar_to_mil, mask_valid_pres_qc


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

        self.bgcparams: xr.DataArray
        self.asort: list[int]
        self.ds_work: xr.Dataset
        self.presaxis: np.ndarray
        self.presmerge: np.ndarray
        self.synth: netCDF4.Dataset

    def check_cycle_inputs(self) -> None:
        """Check the core and B datasets of the cycle before any computation. TODO.

        Raises
        ------
        ValueError
            If the inputs are not coherent, the cycle is lost.
        """
        raise NotImplementedError("check_cycle_inputs is not implemented yet")

    def _dataset_with_params(self) -> xr.Dataset:
        """Dataset where PARAMETER and STATION_PARAMETERS are read: B file, or core
        file for a core-only cycle. Only these 2 variables are cast and loaded.

        Returns
        -------
        xr.Dataset
            PARAMETER and STATION_PARAMETERS of ``self.ds_bgc_raw`` if the cycle has a
            B file, else of ``self.ds_core_raw``.

        Raises
        ------
        ValueError
            If the cycle has no core and no B file. Never happens in the chain: this
            raise is only there for mypy (the return type is never None).
            Message for the future developers: this case is already handled earlier in
            :func:`pysprof.file_selection.build_cycle_datasets`, which creates a cycle
            only when at least one of its files is found.

        Notes
        -----
        MATLAB equivalent (S is the B file, or the core file if no B file):
        :matsprof:`mono:ARGO_simplified_profile:L2082-L2140`
        """
        names = ["PARAMETER", "STATION_PARAMETERS"]
        ds_params: xr.Dataset
        if self.ds_bgc_raw is not None:
            ds_params = cast_Argo_variable_type(self.ds_bgc_raw[names]).load()
            return ds_params
        if self.ds_core_raw is not None:
            ds_params = cast_Argo_variable_type(self.ds_core_raw[names]).load()
            return ds_params
        raise ValueError("no core and no B file for this cycle --> cycle lost")

    def _process_cycle(self, ds_meta: xr.Dataset, voff: dict[str, float]) -> netCDF4.Dataset:
        """Compute the synthetic profile of the cycle.

        Checks the datasets of the cycle, then calls the steps of the computation in
        order. Each step casts and loads only the variables it reads from the raw
        datasets (opened lazily). Each result is stored in ``self``.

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

        # # TODO : check that the inputs have what the cycle needs
        # self.check_cycle_inputs()

        # identify the BGC params of each N_PROF
        self.bgcparams = self.id_param_to_work_on()

        # compute the N_PROF priority order
        self.asort = self.compute_nprof_priority_order(ds_meta)

        # merge the core and B datasets
        self.ds_work = self.build_ds_work()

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
        excluded (see ``resources/bgc_parameters.json``). The params are read in the
        B file, or in the core file for a core-only cycle.

        Returns
        -------
        xr.DataArray
            Boolean table N_PROF x BGC_PARAM, True where the param is in the N_PROF.
            ex::

                N_PROF\\BGC_PARAM   DOXY   NITRATE
                0                  False  False
                1                  True   False
                2                  True   True

            No BGC_PARAM column for a core-only cycle.

        Notes
        -----
        MATLAB equivalent: :matsprof:`mono:ARGO_simplified_profile:L2276-L2298`
        """

        # get PARAMETER/STATION_PARAMETERS from B or C (core-only cycle)
        ds_used = self._dataset_with_params()

        # read whitelist of params to keep and excluded params
        bgc_param_config = resources.files("pysprof") / "resources" / "bgc_parameters.json"
        bgc_param_json = json.loads(bgc_param_config.read_text())
        whitelist = bgc_param_json["bgc_parameters"]
        excluded = bgc_param_json["excluded"]

        # list parameters per n_prof
        bgc_params_per_nprof = []
        for idx in range(ds_used.sizes["N_PROF"]):

            # params of this nprof, first calibration only like MATLAB PARAMETER(:,:,1,i)
            parameters = ds_used.PARAMETER.isel(N_PROF=idx, N_CALIB=0).values
            station_parameters = ds_used.STATION_PARAMETERS.isel(N_PROF=idx).values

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
        """Compute the N_PROF priority order, from the sensors of the meta.

        The N_PROF 0 (primary) is always first. The other N_PROF are sorted
        alphabetically by their sensor signature: the PARAMETER_SENSOR of their
        params in the meta, sorted and joined with ``"_"``. When several N_PROF
        measure the same param at the same place, the first one in this order wins.

        Parameters
        ----------
        ds_meta : xr.Dataset
            Meta dataset of the float.

        Returns
        -------
        list[int]
            N_PROF indices in priority order, ex: ``[0, 2, 1]``.

        Warns
        -----
        UserWarning
            If the meta has no PARAMETER_SENSOR (meta before v3.1), the N_PROF
            order of the profile file is kept.

        Notes
        -----
        MATLAB equivalent: :matsprof:`mono:ARGO_simplified_profile:L2816-L2843`
        """

        # get PARAMETER/STATION_PARAMETERS from B or C (core-only cycle)
        ds_used = self._dataset_with_params()
        n_prof = ds_used.sizes["N_PROF"]

        # meta before v3.1 without PARAMETER_SENSOR ==> keep the N_PROF order of the file
        if "PARAMETER_SENSOR" not in ds_meta:
            format_version = str(ds_meta["FORMAT_VERSION"].values).strip()
            message = (
                f"cycle {self.cycle_number}{self.direction}: no PARAMETER_SENSOR in meta "
                f"(FORMAT_VERSION {format_version}), N_PROF order of the profile file kept"
            )
            warnings.warn(message)
            return list(range(n_prof))

        # PARAMETER_SENSOR of each PARAMETER in the meta
        # ex : {"PRES": "CTD_PRES", "DOXY": "OPTODE_DOXY", ...}
        parameter_sensors = map_vars_to_dict(ds_meta, "PARAMETER", "PARAMETER_SENSOR", duplicate=True)

        # sensor signature of each N_PROF
        # ex : PRES, DOXY --> "CTD_PRES_OPTODE_DOXY"
        signatures = []
        for idx in range(n_prof):

            # params of this nprof, first calibration only like MATLAB PARAMETER(:,:,1,i)
            parameters = np.char.strip(ds_used.PARAMETER.isel(N_PROF=idx, N_CALIB=0).values)
            station_parameters = np.char.strip(ds_used.STATION_PARAMETERS.isel(N_PROF=idx).values)
            nprof_params = set(parameters).union(station_parameters)
            nprof_params.discard("")

            # sensors of these params in the meta, sorted and joined
            nprof_sensors = []
            for param, sensor in parameter_sensors.items():
                if param in nprof_params:
                    nprof_sensors.append(sensor)
            signatures.append("_".join(sorted(nprof_sensors)))

        # N_PROF 0 is first and the others are sorted by signature[idx] or idx if 2 same signature[idx]
        others = []
        for idx in range(1, n_prof):
            others.append((signatures[idx], idx))
        others.sort()

        asort = [0]
        for signature, idx in others:
            asort.append(idx)

        return asort

    def build_ds_work(self) -> xr.Dataset:
        """Merge the core and B datasets in one working dataset ds_work (MATLAB S). TODO."""
        # BGC params of the cycle, ex : ["BBP700", "CDOM", "CHLA", ...]
        bgc_params = list(self.bgcparams.BGC_PARAM.values)
        suffixes = ["", "_QC", "_ADJUSTED", "_ADJUSTED_QC", "_ADJUSTED_ERROR"]

        # copy parameters in ds_work, by case :matsprof:`mono:ARGO_simplified_profile:L2084-L2138`
        # ex : {"PRES": B PRES, "DOXY": B DOXY, ..., "PRES_QC": core PRES_QC, "TEMP": core TEMP, ...}
        variables = {}

        # B file : PRES and BGC params with their suffixes
        if self.ds_bgc_raw is not None:
            b_names = ["PRES"]
            for param in bgc_params:
                for suffix in suffixes:
                    name = param + suffix
                    if name in self.ds_bgc_raw:
                        b_names.append(name)

            # cast (argopy types) and load only these variables
            ds_bgc = cast_Argo_variable_type(self.ds_bgc_raw[b_names]).load()
            for name in b_names:
                variables[name] = ds_bgc[name]

        # core file : PRES, TEMP, PSAL with their suffixes, only if not already copied from B
        if self.ds_core_raw is not None:
            core_names = []
            for param in ["PRES", "TEMP", "PSAL"]:
                for suffix in suffixes:
                    name = param + suffix
                    if name in self.ds_core_raw and name not in variables:
                        core_names.append(name)

            # cast (argopy types) and load only these variables
            ds_core = cast_Argo_variable_type(self.ds_core_raw[core_names]).load()
            for name in core_names:
                variables[name] = ds_core[name]

        # B-only cycle : no PRES_QC, all bad because no info
        else:
            message = (
                f"cycle {self.cycle_number}{self.direction}: no corresponding core file found, "
                "create empty s-profile"
            )
            warnings.warn(message)
            variables["PRES_QC"] = xr.full_like(variables["PRES"], 4, dtype=int)

        ds_work = xr.Dataset(variables)

        # PRES in millidbar
        pres = ds_work["PRES"].fillna(0).astype(np.float64)
        ds_work["PRES"] = pres.copy(data=convert_dbar_to_mil(pres.values))

        # PRES to NaN where PRES_QC is not in 0-3 :matsprof:`mono:ARGO_simplified_profile:L2413-L2417`
        # ex : PRES_QC [1, 4, 3] --> PRES [5300.0, NaN, 10000.0]
        pres_qc_ok = mask_valid_pres_qc(ds_work["PRES_QC"])
        ds_work["PRES"] = ds_work["PRES"].where(pres_qc_ok)

        # PRES values are now in millidbar: change unit to avoir to forget in the future or in copy
        ds_work["PRES"].attrs["units"] = "millidecibar"

        # add the BGC params of each N_PROF (N_PROF x BGC_PARAM), reordered with ds_work below
        ds_work["BGC_PARAMS"] = self.bgcparams

        # keep the N_PROF index of the file as coordinate, ex : [0, 1, 2, 3, 4, 5]
        ds_work = ds_work.assign_coords(N_PROF=np.arange(ds_work.sizes["N_PROF"]))

        # reorder all N_PROF following the priority order :matsprof:`mono:ARGO_simplified_profile:L2826`
        # ex : asort [0, 4, 1, 2, 3, 5] --> N_PROF 4 of the file becomes N_PROF 1 of ds_work
        ds_work = ds_work.isel(N_PROF=self.asort)

        print(ds_work)
        exit()
        return ds_work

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
