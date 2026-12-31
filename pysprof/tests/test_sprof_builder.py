import pytest
import xarray as xr
from argopy import ArgoFloat

from pysprof.sprof_builder import SProfBuilder


@pytest.fixture
def meta():
    """
    Small meta: PRES by the CTD, DOXY by the optode, DOXY2 by a second optode, one optode offset.
    xr.Dataset shape = (N_PARAM, N_LAUNCH_CONFIG_PARAM)
    """
    return xr.Dataset(
        {
            "FORMAT_VERSION": ((), "3.1"),
            "PARAMETER": ("N_PARAM", ["PRES", "DOXY", "DOXY2"]),
            "PARAMETER_SENSOR": ("N_PARAM", ["CTD_PRES", "OPTODE_DOXY", "OPTODE_DOXY_2"]),
            "LAUNCH_CONFIG_PARAMETER_NAME": (
                "N_LAUNCH_CONFIG_PARAM",
                ["CONFIG_CycleTime_hours", "CONFIG_OptodeVerticalPressureOffset_dbar"],
            ),
            "LAUNCH_CONFIG_PARAMETER_VALUE": ("N_LAUNCH_CONFIG_PARAM", [24.0, -0.06]),
        }
    )


# ----------------------------------------------------------------------
# check_meta (called by __init__)
# ----------------------------------------------------------------------


def test_check_meta(meta):
    """A meta with PARAMETER, PARAMETER_SENSOR and FORMAT_VERSION is accepted."""
    SProfBuilder(meta, {})


def test_check_meta_without_parameter():
    """No PARAMETER in the meta, the whole float is abandoned."""
    with pytest.raises(ValueError, match="PARAMETER"):
        SProfBuilder(xr.Dataset(), {})


def test_check_meta_offsets_without_parameter_sensor(meta):
    """Vertical offsets but no PARAMETER_SENSOR, the whole float is abandoned."""
    with pytest.raises(ValueError, match="PARAMETER_SENSOR"):
        SProfBuilder(meta.drop_vars("PARAMETER_SENSOR"), {})


def test_check_meta_no_offset_without_parameter_sensor(meta):
    """Direct rule from matsprof: PARAMETER_SENSOR is only needed if there are vertical offsets."""
    meta["LAUNCH_CONFIG_PARAMETER_NAME"] = (
                                            "N_LAUNCH_CONFIG_PARAM",
                                            ["CONFIG_CycleTime_hours", "CONFIG_Other"],
                                        )
    SProfBuilder(meta.drop_vars("PARAMETER_SENSOR"), {})


def test_check_meta_no_parameter_sensor_no_format_version(meta):
    """No PARAMETER_SENSOR and no FORMAT_VERSION, the whole float is abandoned."""
    meta["LAUNCH_CONFIG_PARAMETER_NAME"] = (
        "N_LAUNCH_CONFIG_PARAM",
        ["CONFIG_CycleTime_hours", "CONFIG_Other"],
    )
    with pytest.raises(ValueError, match="FORMAT_VERSION"):
        SProfBuilder(meta.drop_vars(["PARAMETER_SENSOR", "FORMAT_VERSION"]), {})


# ----------------------------------------------------------------------
# compute_offset_by_parameter
# ----------------------------------------------------------------------


def test_compute_offset_by_parameter(meta):
    """Direct rule from matsprof: the optode offset in millidbar goes to DOXY only.

    The second optode (secondary sensor) is excluded.
    """
    voff = SProfBuilder(meta, {}).compute_offset_by_parameter()
    assert voff == {"PRES": 0.0, "DOXY": -60.0, "DOXY2": 0.0}


def test_compute_offset_numbered_sensor(meta):
    """An offset of the second optode goes to the parameters of the second optode only."""
    meta["LAUNCH_CONFIG_PARAMETER_NAME"] = (
                                            "N_LAUNCH_CONFIG_PARAM",
                                            ["CONFIG_CycleTime_hours", 
                                             "CONFIG_Optode_2VerticalPressureOffset_dbar"],
                                        )
    voff = SProfBuilder(meta, {}).compute_offset_by_parameter()
    assert voff == {"PRES": 0.0, "DOXY": 0.0, "DOXY2": -60.0}


def test_compute_offset_no_offset(meta):
    """No vertical offset in the launch configuration, every parameter keeps 0."""
    meta["LAUNCH_CONFIG_PARAMETER_NAME"] = (
                                            "N_LAUNCH_CONFIG_PARAM",
                                            ["CONFIG_CycleTime_hours", "CONFIG_Other"],
                                        )
    voff = SProfBuilder(meta, {}).compute_offset_by_parameter()
    assert voff == {"PRES": 0.0, "DOXY": 0.0, "DOXY2": 0.0}


def test_compute_offset_no_launch_config(meta):
    """Direct rule from matsprof: no launch configuration, warning and every parameter keeps 0."""
    builder = SProfBuilder(meta.drop_vars("LAUNCH_CONFIG_PARAMETER_NAME"), {})
    with pytest.warns(UserWarning, match="LAUNCH_CONFIG_PARAMETER_NAME"):
        voff = builder.compute_offset_by_parameter()
    assert voff == {"PRES": 0.0, "DOXY": 0.0, "DOXY2": 0.0}


def test_compute_offset_unknown_sensor(meta):
    """Unknown short sensor name, the whole float is abandoned."""
    meta["LAUNCH_CONFIG_PARAMETER_NAME"] = (
                                            "N_LAUNCH_CONFIG_PARAM",
                                            ["CONFIG_CycleTime_hours", 
                                             "CONFIG_UNKNWVerticalPressureOffset_dbar"],
                                        )
    with pytest.raises(ValueError, match="unknw"):
        SProfBuilder(meta, {}).compute_offset_by_parameter()


def test_compute_offset_6901580(mini_gdac):
    """Test real offsets of float 6901580.

    Meta offsets: Eco 0.1, Ocr -0.08, Optode -0.06, Suna 1.5 dbar.
    """
    af = ArgoFloat(6901580, host=str(mini_gdac))
    voff = SProfBuilder(af.dataset("meta"), {}).compute_offset_by_parameter()

    assert voff["PRES"] == 0.0
    assert voff["TEMP"] == 0.0
    assert voff["DOXY"] == -60.0
    assert voff["DOWN_IRRADIANCE380"] == -80.0
    assert voff["DOWNWELLING_PAR"] == -80.0
    assert voff["CHLA"] == 100.0
    assert voff["BBP700"] == 100.0
    assert voff["NITRATE"] == 1500.0
