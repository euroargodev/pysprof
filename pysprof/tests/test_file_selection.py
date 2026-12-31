import pytest

from pysprof.file_selection import (
    argopy_key_to_internal,
    build_cycle_datasets,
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
# build_cycle_datasets
# ----------------------------------------------------------------------
# the datasets are only stored, not read : a string is enough


def test_build_cycle_datasets():
    """Group the datasets by cycle and direction, None for a missing core or B file."""
    datasets = {
        3: "ds 3",
        "B3": "ds B3",  # cycle 3 ascending : core + B
        "3D": "ds 3D",  # cycle 3 descending : core only
        "B4": "ds B4",  # cycle 4 ascending : B only
    }
    assert build_cycle_datasets(datasets) == {
        (3, "A"): {"core": "ds 3", "b": "ds B3"},
        (3, "D"): {"core": "ds 3D", "b": None},
        (4, "A"): {"core": None, "b": "ds B4"},
    }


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
    """Direct rule from matsprof: S and aux files are ignored, see filter_profiles."""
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
    """Direct rule from matsprof: no warning for a core float (no B file at all), see warn_missing_b_files."""
    cycle_datasets = {
        (3, "A"): {"core": "ds", "b": None},
        (4, "A"): {"core": "ds", "b": None},
    }
    warn_missing_b_files(cycle_datasets)
    assert len(recwarn) == 0


def test_warn_missing_b_files_bgc_float(recwarn):
    """Direct rule from matsprof: warning only for the core-only cycle of a BGC float,
    see warn_missing_b_files."""
    cycle_datasets = {
        (3, "A"): {"core": "ds", "b": "ds"},
        (4, "A"): {"core": "ds", "b": None},  # core-only cycle
    }
    warn_missing_b_files(cycle_datasets)
    assert len(recwarn) == 1
    assert "cycle 4A" in str(recwarn[0].message)
