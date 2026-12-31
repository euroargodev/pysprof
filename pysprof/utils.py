# utils.py : small helpers shared by SProfBuilder and Cycle

import numpy as np
import xarray as xr


def convert_dbar_to_mil(pres: float | np.ndarray) -> float | np.ndarray:
    """Convert pressures in dbar into pressures in millidbar.

    Rounded like MATLAB ``int32``: 0.5 away from zero. NaN stays NaN.
    The result is a float with integer values.

    Parameters
    ----------
    pres : float | np.ndarray
        Pressure(s) in dbar, ex: ``-0.06`` or ``np.array([0.33, 1.5, np.nan])``.

    Returns
    -------
    float | np.ndarray
        Pressure(s) in millidbar, ex: ``-60.0`` or ``np.array([330., 1500., nan])``.

    Notes
    -----
    MATLAB equivalent: ``int32(1e3*pres)``, ex: :matsprof:`mono:ARGO_simplified_profile:L2610`
    """
    return np.sign(pres) * np.floor(np.abs(pres) * 1e3 + 0.5)


def convert_mil_to_dbar(pres: float | np.ndarray) -> float | np.ndarray:
    """Convert pressures in millidbar into pressures in dbar. NaN stays NaN.

    Parameters
    ----------
    pres : float | np.ndarray
        Pressure(s) in millidbar, ex: ``-60.0`` or ``np.array([330., 1500., np.nan])``.

    Returns
    -------
    float | np.ndarray
        Pressure(s) in dbar, ex: ``-0.06`` or ``np.array([0.33, 1.5, nan])``.

    Notes
    -----
    MATLAB equivalent: ``double(pres)/1e3``, ex: :matsprof:`mono:ARGO_simplified_profile:L3392-L3395`
    """
    return pres / 1e3


def mask_valid_pres_qc(qc: xr.DataArray) -> xr.DataArray:
    """Mask of the usable pressures: True where PRES_QC is in 0-3.

    Parameters
    ----------
    qc : xr.DataArray
        PRES_QC as integers, ex: ``[1, 4, 3]``.

    Returns
    -------
    xr.DataArray
        True where the pressure is usable, ex: ``[True, False, True]``.

    Notes
    -----
    MATLAB equivalent: ``ismember(S.PRES_QC.value,[0 1 2 3])``,
    ex: :matsprof:`mono:ARGO_simplified_profile:L2415`
    """
    return qc.isin([0, 1, 2, 3])


def mask_valid_param_qc(qc: xr.DataArray) -> xr.DataArray:
    """Mask of the acceptable values of a param (raw or adjusted): True where its QC is in 0-5.

    Parameters
    ----------
    qc : xr.DataArray
        QC of a param as integers, ex: ``[1, 8, 5]``.

    Returns
    -------
    xr.DataArray
        True where the value is acceptable, ex: ``[True, False, True]``.

    Notes
    -----
    MATLAB equivalent: ``ismember(yqc,[0 1 2 3 4 5])``,
    ex: :matsprof:`mono:ARGO_simplified_profile:L3049`
    """
    return qc.isin([0, 1, 2, 3, 4, 5])
