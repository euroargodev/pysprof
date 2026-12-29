import pytest
import xarray as xr

from pysprof.sprof_builder import SProfBuilder


# ----------------------------------------------------------------------
# check_meta (called by __init__)
# ----------------------------------------------------------------------


def test_check_meta():
    """A meta with PARAMETER is accepted."""
    meta = xr.Dataset({"PARAMETER": ("N_PARAM", ["PRES", "TEMP"])})
    SProfBuilder(meta, {})


def test_check_meta_without_parameter():
    """No PARAMETER in the meta, the whole float is abandoned."""
    with pytest.raises(ValueError, match="PARAMETER"):
        SProfBuilder(xr.Dataset(), {})
