import pytest
import xarray as xr
from argopy import ArgoFloat


def test_sprof_no_meta(mini_gdac):
    """MATLAB parity: no meta file, the whole float is abandoned, see SProfExtension.__call__."""
    (mini_gdac / "dac/coriolis/6901580/6901580_meta.nc").unlink()
    af = ArgoFloat(6901580, host=str(mini_gdac))
    with pytest.raises(FileNotFoundError, match="meta file not found"):
        af.sprof()


def test_sprof_accessor_preparation(mini_gdac):
    """Files of the mini GDAC are selected, opened and grouped by cycle and direction."""
    af = ArgoFloat(6901580, host=str(mini_gdac))
    with pytest.warns(UserWarning, match="cycle 5A"):  # cycle 5 : core only
        sprofs = af.sprof()

    assert set(sprofs.cycle_datasets) == {(4, "A"), (4, "D"), (5, "A")}
    assert sprofs.cycle_datasets[(5, "A")]["b"] is None
    assert isinstance(sprofs.cycle_datasets[(4, "A")]["b"], xr.Dataset)
