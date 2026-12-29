import pytest

from pysprof.file_selection import (
    argopy_key_to_internal,
    filter_profiles,
    normalize_cyc,
    warn_missing_b_files,
)


# ----------------------------------------------------------------------
# argopy_key_to_internal
# ----------------------------------------------------------------------


@pytest.mark.parametrize(
    "key, expected",
    [
        (23, (23, "A", "core")),  # core ascending : argopy gives an int
        ("23D", (23, "D", "core")),
        ("B23", (23, "A", "b")),
        ("B23D", (23, "D", "b")),
    ],
)
def test_argopy_key_to_internal(key, expected):
    """Read cycle number, direction and kind of the 4 kinds of key."""
    assert argopy_key_to_internal(key) == expected


# ----------------------------------------------------------------------
# normalize_cyc
# ----------------------------------------------------------------------


@pytest.mark.parametrize(
    "cyc, expected",
    [
        (None, None),  # None means all cycles
        (4, [4]),
        ("4", [4]),
        ([1, "2"], [1, 2]),
    ],
)
def test_normalize_cyc(cyc, expected):
    """Turn the requested cycles into a list of int."""
    assert normalize_cyc(cyc) == expected


def test_normalize_cyc_not_int():
    """A cycle that is not an int raises a ValueError."""
    with pytest.raises(ValueError):
        normalize_cyc("a")


# ----------------------------------------------------------------------
# filter_profiles
# ----------------------------------------------------------------------


@pytest.fixture
def available():
    """Fake output of af.ls_profiles() : cycle 3 (asc + desc, core + B),
    cycle 4 (core asc), plus S and aux files. Paths are not read, only keys matter."""
    return {
        3: "R_003.nc",
        "3D": "R_003D.nc",
        "B3": "BR_003.nc",
        "B3D": "BR_003D.nc",
        4: "R_004.nc",
        "S3": "SR_003.nc",
        "11aux": "R_011_aux.nc",
    }


def test_filter_profiles_ignores_s_and_aux(available):
    """MATLAB parity: S and aux files are ignored, see filter_profiles."""
    filtered = filter_profiles(available, cyc=None, descending=True)
    assert "S3" not in filtered
    assert "11aux" not in filtered


@pytest.mark.parametrize(
    "cyc, descending, expected_keys",
    [
        (None, True, {3, "3D", "B3", "B3D", 4}),  # all cycles, all directions
        (None, False, {3, "B3", 4}),  # descending profiles removed
        ([3], True, {3, "3D", "B3", "B3D"}),  # only cycle 3
        ([4], False, {4}),
    ],
)
def test_filter_profiles(available, cyc, descending, expected_keys):
    """Keep only the requested cycles and directions."""
    filtered = filter_profiles(available, cyc, descending)
    assert set(filtered) == expected_keys


def test_filter_profiles_warns_missing_cycle(available):
    """A requested cycle without file gives a warning, the other cycles are kept."""
    with pytest.warns(UserWarning, match="cycle 99"):
        filtered = filter_profiles(available, cyc=[3, 99], descending=False)
    assert filtered == {3: available[3], "B3": available["B3"]}


def test_filter_profiles_nothing_to_process(available):
    """No file to process: warning for the requested cycle, then FileNotFoundError."""
    with pytest.warns(UserWarning, match="cycle 99"):
        with pytest.raises(FileNotFoundError):
            filter_profiles(available, cyc=[99], descending=True)


# ----------------------------------------------------------------------
# warn_missing_b_files
# ----------------------------------------------------------------------
# the datasets are only compared to None : a string is enough


def test_warn_missing_b_files_core_float(recwarn):
    """MATLAB parity: no warning for a core float (no B file at all), see warn_missing_b_files."""
    cycle_datasets = {
        (3, "A"): {"core": "ds", "b": None},
        (4, "A"): {"core": "ds", "b": None},
    }
    warn_missing_b_files(cycle_datasets)
    assert len(recwarn) == 0


def test_warn_missing_b_files_bgc_float(recwarn):
    """MATLAB parity: warning only for the core-only cycle of a BGC float,
    see warn_missing_b_files."""
    cycle_datasets = {
        (3, "A"): {"core": "ds", "b": "ds"},
        (4, "A"): {"core": "ds", "b": None},  # core-only cycle
    }
    warn_missing_b_files(cycle_datasets)
    assert len(recwarn) == 1
    assert "cycle 4A" in str(recwarn[0].message)
