# sprof builders object definition 


import json
import warnings
from fnmatch import fnmatchcase
from importlib import resources

import netCDF4
import xarray as xr
from argopy.utils.mappers import map_vars_to_dict

from pysprof.cycle import Cycle
from pysprof.file_selection import internal_to_argopy_key
from pysprof.utils import convert_dbar_to_mil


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
            If the meta has no ``PARAMETER`` field, or if the launch configuration has
            vertical offsets and the meta has no ``PARAMETER_SENSOR`` field, or if the
            meta has neither ``PARAMETER_SENSOR`` nor ``FORMAT_VERSION``.
            The whole float is abandoned.

        Notes
        -----
        Not checked here by MATLAB:

        - ``PARAMETER`` is read without condition for each cycle,
          so every cycle fails and no S-profile is produced
          :matsprof:`mono:ARGO_simplified_profile:L2816`
        - ``PARAMETER_SENSOR`` is read only if there are vertical offsets,
          every cycle then fails :matsprof:`mono:ARGO_simplified_profile:L2572-L2576`
        - ``FORMAT_VERSION`` is read for the warning when there is no ``PARAMETER_SENSOR``,
          if no FORMAT_VERSION every cycle fails :matsprof:`mono:ARGO_simplified_profile:L2827-L2834`
        """
        meta = self.ds_meta

        # PARAMETER : needed for every cycle
        if "PARAMETER" not in meta:
            raise ValueError("meta file does not contain PARAMETER --> abort all float process")

        # PARAMETER_SENSOR : needed only if the launch configuration has vertical offsets
        if "LAUNCH_CONFIG_PARAMETER_NAME" in meta and "PARAMETER_SENSOR" not in meta:
            # name of the vertical offsets, upper/lower case ignored
            # ex : "verticalpressureoffset_dbar"
            mapping_file = resources.files("pysprof") / "resources" / "vertical_offset_sensors.json"
            vertical_offset_json = json.loads(mapping_file.read_text())
            vertical_offset_key = vertical_offset_json["vertical_offset_key"].lower()

            # names of the launch configuration
            # ex : ["config_cycletime_hours", "config_optodeverticalpressureoffset_dbar", ...]
            names = []
            for name in meta["LAUNCH_CONFIG_PARAMETER_NAME"].values:
                names.append(str(name).strip().lower())

            # is there at least one vertical offset ?
            has_offsets = False
            for name in names:
                if vertical_offset_key in name:
                    has_offsets = True

            if has_offsets:
                message = "meta has vertical offsets but no PARAMETER_SENSOR --> abort all float process"
                raise ValueError(message)

        # FORMAT_VERSION : needed if no PARAMETER_SENSOR (warning of the N_PROF priority order)
        if "PARAMETER_SENSOR" not in meta and "FORMAT_VERSION" not in meta:
            message = "meta has no PARAMETER_SENSOR and no FORMAT_VERSION --> abort all float process"
            raise ValueError(message)

    @classmethod
    def run(cls, meta: xr.Dataset, cycle_datasets: dict) -> "SProfBuilder":
        """Build the SProfBuilder and process all cycles."""
        builder = cls(meta, cycle_datasets)
        # execute the process of all files
        builder._process()
        return builder

    def compute_offset_by_parameter(self) -> dict[str, float]:
        """Vertical pressure offset of each parameter of the meta in millidbar.

        The offsets are read in the launch configuration of the meta
        (``CONFIG_<sensor>VerticalPressureOffset_dbar``, ex: ``CONFIG_OptodeVerticalPressureOffset_dbar``),
        then given to all the parameters measured by this sensor (``PARAMETER_SENSOR``).
        A parameter without offset gets 0.

        Returns
        -------
        dict[str, float]
            Offset of each ``PARAMETER`` of the meta in millidbar (integer values),
            ex: ``{"PRES": 0.0, "DOXY": -60.0, "NITRATE": 1500.0}``.

        Raises
        ------
        ValueError
            If offsets exist and a short sensor name is unknown, the whole float is lost.
            MATLAB only warns, then crashes on every cycle (undefined ``sensorind``),
            same result: here one explicit error instead
            :matsprof:`mono:ARGO_simplified_profile:L2543-L2564`.

        Warns
        -----
        UserWarning
            If the meta has no ``LAUNCH_CONFIG_PARAMETER_NAME`` (no offset applied).

        Notes
        -----
        MATLAB equivalent: :matsprof:`mono:ARGO_simplified_profile:L2495-L2650`.
        MATLAB computes the offsets for each cycle but here only once in check_meta.
        """
        meta = self.ds_meta

        # every parameter of the meta starts with no offset
        # ex : {"PRES": 0.0, "TEMP": 0.0, "DOXY": 0.0, ...}
        parameters = [str(p).strip() for p in meta["PARAMETER"].values]
        voff = {param: 0.0 for param in parameters}

        # pre-v3.1 meta files might not have the launch configuration
        if "LAUNCH_CONFIG_PARAMETER_NAME" not in meta:
            message = "meta has no LAUNCH_CONFIG_PARAMETER_NAME, no vertical sensor offsets corrected"
            warnings.warn(message, stacklevel=2)
            return voff

        # load maping in vertical_offset_json
        mapping_file = resources.files("pysprof") / "resources" / "vertical_offset_sensors.json"
        vertical_offset_json = json.loads(mapping_file.read_text())
        
        # launch configuration : name (which contains the short sensor name) and value
        # ex : {..., "CONFIG_OptodeVerticalPressureOffset_dbar": -0.06, ...}
        launch_config = map_vars_to_dict(
            meta, "LAUNCH_CONFIG_PARAMETER_NAME", "LAUNCH_CONFIG_PARAMETER_VALUE", duplicate=True
        )

        # short sensor names and the PARAMETER_SENSOR names of their parameters
        # ex : {..., "optode": ["OPTODE_DOXY"], ...}
        sensors_mapping = vertical_offset_json["sensors"]

        # end of the name of the vertical offsets in the launch configuration (upper/lower case ignored)
        # ex : "verticalpressureoffset_dbar"
        vertical_offset_key = vertical_offset_json["vertical_offset_key"].lower()

        # phase 1 : mixes launch_config and sensors_mapping : each offset is given to all the
        # PARAMETER_SENSOR names of its sensor. 
        #   launch_config   {"CONFIG_OptodeVerticalPressureOffset_dbar": -0.06, ...}
        #   transform it by isolating sensor name :
        #       {"Optode": -0.06, ...}
        #   associate with : sensors_mapping {"optode": ["OPTODE_DOXY"], ...}
        #   result {"OPTODE_DOXY": -60.0, ...}
        offsets_by_parameter_sensor = {}
        for param_name, voffset in launch_config.items():
            # launch configuration parameters other than vertical offsets are not processed
            if vertical_offset_key not in param_name.lower():
                continue

            # short sensor name and its number if any
            # ex : "CONFIG_Optode_2VerticalPressureOffset_dbar" --> "optode_2" 
            # --> "optode" (sensor_name) and "_2" (sensor_number)
            sensor_full_name = param_name.lower().removeprefix("config_").removesuffix(vertical_offset_key)
            sensor_name = sensor_full_name.rstrip("0123456789_") # remove any character in provided string
            sensor_number = sensor_full_name.removeprefix(sensor_name) 

            if sensor_name not in sensors_mapping:
                message = f"unknown short sensor name in meta: {sensor_name} --> abort all float process"
                raise ValueError(message)

            # the offset is given to every PARAMETER_SENSOR name of the sensor (with its number if any)
            # ex : "optode" --> "OPTODE_DOXY", "optode_2" --> "OPTODE_DOXY_2"
            for mapping_candidate in sensors_mapping[sensor_name]:
                offset = float(convert_dbar_to_mil(voffset))
                offsets_by_parameter_sensor[mapping_candidate + sensor_number] = offset

        # no vertical offset in the launch configuration : every parameter keeps 0
        if not offsets_by_parameter_sensor:
            return voff

        # sensor of each parameter (PARAMETER_SENSOR is checked in check_meta)
        # ex : {..., "TEMP_DOXY": "OPTODE_DOXY", "DOXY": "OPTODE_DOXY", ...}
        parameter_sensors = map_vars_to_dict(meta, "PARAMETER", "PARAMETER_SENSOR", duplicate=True)

        # phase 2 : vertical offset of each parameter in millidbar
        # mixes parameter_sensors and offsets_by_parameter_sensor : each parameter takes the offset
        # of its PARAMETER_SENSOR (exact match, secondary sensors excluded)
        #   parameter_sensors           {"TEMP_DOXY": "OPTODE_DOXY", "DOXY": "OPTODE_DOXY", ...}
        #   offsets_by_parameter_sensor {"OPTODE_DOXY": -60.0, ...}
        #   voff                        {"TEMP_DOXY": -60.0, "DOXY": -60.0, ...}
        for param, parameter_sensor in parameter_sensors.items():
            for sensor, offset in offsets_by_parameter_sensor.items():
                # ex : "RADIOMETER_DOWN_IRR380" matches "RADIOMETER_DOWN_IRR[0-9][0-9][0-9]"
                if fnmatchcase(parameter_sensor, sensor):
                    voff[param] = offset

        return voff
    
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
