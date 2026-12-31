import netCDF4
import pytest
import xarray as xr
from argopy.utils.casting import cast_Argo_variable_type

from pysprof.cycle import Cycle


@pytest.fixture
def cycle():
    """
    Small cycle with 3 N_PROF: core params only, DOXY, NITRATE and BBP700.
    PARAMETER shape = (N_PROF, N_CALIB, N_PARAM), STATION_PARAMETERS shape = (N_PROF, N_PARAM)
    """
    ds_bgc = xr.Dataset(
        {
            "PARAMETER": (
                ("N_PROF", "N_CALIB", "N_PARAM"),
                [
                    [["PRES", "TEMP", "PSAL"]],
                    [["PRES", "DOXY", ""]],
                    [["PRES", "NITRATE", "BBP700"]],
                ],
            ),
            "STATION_PARAMETERS": (
                ("N_PROF", "N_PARAM"),
                [
                    ["PRES", "TEMP", "PSAL"],
                    ["PRES", "DOXY", ""],
                    ["PRES", "NITRATE", "BBP700"],
                ],
            ),
        }
    )
    cycle = Cycle(4, "A", None, ds_bgc)
    cycle.ds_bgc = ds_bgc
    return cycle


# ----------------------------------------------------------------------
# id_param_to_work_on
# ----------------------------------------------------------------------


def test_id_param_to_work_on(cycle):
    """Table N_PROF x BGC_PARAM, True where the param is in the N_PROF, sorted columns."""
    bgcparams = cycle.id_param_to_work_on()

    assert bgcparams.dims == ("N_PROF", "BGC_PARAM")
    assert list(bgcparams.BGC_PARAM.values) == ["BBP700", "DOXY", "NITRATE"]
    assert bgcparams.values.tolist() == [
        [False, False, False],
        [False, True, False],
        [True, False, True],
    ]


def test_id_param_to_work_on_whitelist(cycle):
    """Direct rule from matsprof: a param is kept if its name starts with a whitelist name.

    DOXY2 and CHLA_FLUORESCENCE are kept, TEMP_DOXY and BBP (no digit) are not.
    """
    cycle.ds_bgc["PARAMETER"] = (
        ("N_PROF", "N_CALIB", "N_PARAM"),
        [
            [["DOXY2", "CHLA_FLUORESCENCE", ""]],
            [["TEMP_DOXY", "BBP", ""]],
            [["", "", ""]],
        ],
    )
    cycle.ds_bgc["STATION_PARAMETERS"] = cycle.ds_bgc["PARAMETER"].isel(N_CALIB=0)

    bgcparams = cycle.id_param_to_work_on()

    assert list(bgcparams.BGC_PARAM.values) == ["CHLA_FLUORESCENCE", "DOXY2"]


def test_id_param_to_work_on_excluded(cycle):
    """Direct rule from matsprof: TEMP_CNDC, MTIME, NB_SAMPLE_*, *_MED and *_STD are removed."""
    cycle.ds_bgc["PARAMETER"] = (
        ("N_PROF", "N_CALIB", "N_PARAM"),
        [
            [["DOXY", "DOXY_MED", "DOXY_STD"]],
            [["TEMP_CNDC", "MTIME", "NB_SAMPLE_CTD"]],
            [["", "", ""]],
        ],
    )
    cycle.ds_bgc["STATION_PARAMETERS"] = cycle.ds_bgc["PARAMETER"].isel(N_CALIB=0)

    bgcparams = cycle.id_param_to_work_on()

    assert list(bgcparams.BGC_PARAM.values) == ["DOXY"]


def test_id_param_to_work_on_station_parameters(cycle):
    """Direct rule from matsprof: params of PARAMETER and STATION_PARAMETERS are merged."""
    cycle.ds_bgc["STATION_PARAMETERS"] = (
        ("N_PROF", "N_PARAM"),
        [
            ["PRES", "TEMP", "CDOM"],
            ["PRES", "DOXY", ""],
            ["PRES", "NITRATE", "BBP700"],
        ],
    )

    bgcparams = cycle.id_param_to_work_on()

    assert bgcparams.sel(BGC_PARAM="CDOM").values.tolist() == [True, False, False]


def test_id_param_to_work_on_first_calibration(cycle):
    """Direct rule from matsprof: only the first calibration of PARAMETER is read. Not seen IRL for now"""
    cycle.ds_bgc = xr.Dataset(
        {
            "PARAMETER": (
                ("N_PROF", "N_CALIB", "N_PARAM"),
                [[["PRES", "DOXY"], ["PRES", "CHLA"]]],
            ),
            "STATION_PARAMETERS": (("N_PROF", "N_PARAM"), [["PRES", ""]]),
        }
    )

    bgcparams = cycle.id_param_to_work_on()

    assert list(bgcparams.BGC_PARAM.values) == ["DOXY"]


def test_id_param_to_work_on_no_b_file(cycle):
    """No B file, the cycle is lost."""
    cycle.ds_bgc = None

    with pytest.raises(ValueError, match="no B file"):
        cycle.id_param_to_work_on()


def test_id_param_to_work_on_6901580(mini_gdac):
    """Test real BGC params of cycle 4 ascending of float 6901580, compared to its S file."""
    profiles = mini_gdac / "dac" / "coriolis" / "6901580" / "profiles"
    ds_bgc = cast_Argo_variable_type(xr.open_dataset(profiles / "BD6901580_004.nc")).load()
    cycle = Cycle(4, "A", None, ds_bgc)
    cycle.ds_bgc = ds_bgc

    bgcparams = cycle.id_param_to_work_on()

    # BGC params of the S file: its STATION_PARAMETERS without the core params
    with netCDF4.Dataset(profiles / "SD6901580_004.nc") as ds_s:
        s_station_parameters = netCDF4.chartostring(ds_s["STATION_PARAMETERS"][0])
    s_bgc_params = []
    for param in s_station_parameters:
        if param.strip() not in ["PRES", "TEMP", "PSAL"]:
            s_bgc_params.append(param.strip())

    assert sorted(bgcparams.BGC_PARAM.values) == sorted(s_bgc_params)

    # N_PROF of each BGC param in the B file
    assert bgcparams.sizes["N_PROF"] == 6
    assert bgcparams.isel(N_PROF=0).values.tolist() == [False] * 10
    assert bgcparams.isel(N_PROF=1).values.tolist() == [False] * 10
    assert list(bgcparams.BGC_PARAM.values[bgcparams.isel(N_PROF=2).values]) == ["DOXY"]
    assert list(bgcparams.BGC_PARAM.values[bgcparams.isel(N_PROF=3).values]) == [
        "DOWNWELLING_PAR",
        "DOWN_IRRADIANCE380",
        "DOWN_IRRADIANCE412",
        "DOWN_IRRADIANCE490",
    ]
    assert list(bgcparams.BGC_PARAM.values[bgcparams.isel(N_PROF=4).values]) == [
        "BBP700",
        "CDOM",
        "CHLA",
        "CHLA_FLUORESCENCE",
    ]
    assert list(bgcparams.BGC_PARAM.values[bgcparams.isel(N_PROF=5).values]) == ["NITRATE"]
