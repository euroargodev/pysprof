import shutil
from pathlib import Path

import pytest

import pysprof  # noqa: F401  (register af.sprof for all tests)




@pytest.fixture
def mini_gdac(tmp_path):
    """Copy of the mini GDAC in tmp_path (the test can delete files).

    Give ``str(mini_gdac)`` to ArgoFloat : argopy does not accept a Path as host.
    """
    # mini GDAC of float 6901580, stored in git
    mini_gdac_dir = Path(__file__).parent / "data" / "mini_gdac"
    
    gdac = tmp_path / "gdac"
    shutil.copytree(mini_gdac_dir, gdac)
    return gdac
