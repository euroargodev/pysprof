import numpy as np
import pytest
import xarray as xr

from pysprof.utils import (
    convert_dbar_to_mil,
    convert_mil_to_dbar,
    mask_valid_param_qc,
    mask_valid_pres_qc,
)


@pytest.mark.parametrize(
    "pres, expected",
    [
        (-0.06, -60.0),
        (1.5, 1500.0),
        (0.0005, 1.0),  # MATLAB int32 : 0.5 away from zero
        (-0.0005, -1.0),
    ],
)
def test_convert_dbar_to_mil(pres, expected):
    """Direct rule from matsprof: rounded like int32(1e3*pres)."""
    assert convert_dbar_to_mil(pres) == expected


def test_convert_dbar_to_mil_array():
    """An array is converted, NaN stays NaN."""
    result = convert_dbar_to_mil(np.array([0.33, 1.5, np.nan]))
    np.testing.assert_array_equal(result, [330.0, 1500.0, np.nan])


def test_convert_mil_to_dbar_array():
    """An array is converted back to dbar, NaN stays NaN."""
    result = convert_mil_to_dbar(np.array([330.0, 1500.0, np.nan]))
    np.testing.assert_array_equal(result, [0.33, 1.5, np.nan])


def test_mask_valid_pres_qc():
    """Direct rule from matsprof: a pressure is usable if its PRES_QC is in 0-3."""
    qc = xr.DataArray([0, 1, 2, 3, 4, 5, 8, 9], dims="N_LEVELS")

    mask = mask_valid_pres_qc(qc)

    assert mask.values.tolist() == [True, True, True, True, False, False, False, False]


def test_mask_valid_param_qc():
    """Direct rule from matsprof: a param value is acceptable if its QC is in 0-5."""
    qc = xr.DataArray([0, 1, 2, 3, 4, 5, 8, 9], dims="N_LEVELS")

    mask = mask_valid_param_qc(qc)

    assert mask.values.tolist() == [True, True, True, True, True, True, False, False]
