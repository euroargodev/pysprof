import pytest
from argopy import ArgoFloat


def test_sprof_no_meta(mini_gdac):
    """Direct rule from matsprof: no meta file, the whole float is abandoned, see SProfExtension.__call__."""
    (mini_gdac / "dac/coriolis/6901580/6901580_meta.nc").unlink()
    af = ArgoFloat(6901580, host=str(mini_gdac))
    with pytest.raises(FileNotFoundError, match="meta file not found"):
        af.sprof()


def test_sprof_accessor_preparation(mini_gdac):
    """Files of the mini GDAC are selected, opened, grouped, then given to SProfBuilder."""
    af = ArgoFloat(6901580, host=str(mini_gdac))
    with pytest.warns(UserWarning, match="cycle 5A"):  # cycle 5 : core only
        with pytest.raises(NotImplementedError):  # processing not implemented yet
            af.sprof()
