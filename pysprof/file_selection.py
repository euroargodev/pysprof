# file_selection.py : select the profile files of a float and check them

import warnings


# ----------------------------------------------------------------------
# 1) keys : convert between the argopy keys of af.ls_profiles() and the internal
#    convention of pysprof (ex : "B23D" <--> (23, "D", "b"))
# ----------------------------------------------------------------------


def argopy_key_to_internal(key: int | str) -> tuple[int, str, str]:
    """Convert a core or B key of ``af.ls_profiles()`` to the internal convention of pysprof.

    Parameters
    ----------
    key : int | str
        Key of a core or B profile file (not S, not aux).

    Returns
    -------
    tuple[int, str, str]
        (cycle_number, direction "A" or "D", kind "core" or "b")
    """
    # ex : 23     --> (23, "A", "core")
    #      "23D"  --> (23, "D", "core")
    #      "B23"  --> (23, "A", "b")
    #      "B23D" --> (23, "D", "b")
    name = str(key)
    kind = "b" if name.startswith("B") else "core"
    direction = "D" if name.endswith("D") else "A"
    cycle_number = int(name.removeprefix("B").removesuffix("D"))
    return cycle_number, direction, kind


def internal_to_argopy_key(cycle_number: int, direction: str, kind: str) -> str:
    """
    inverse of argopy_key_to_internal to recreate monodata dict
    """
    # TODO : not implemented yet
    raise NotImplementedError("internal_to_argopy_key is not implemented yet")


def build_cycle_datasets(datasets: dict) -> dict:
    """Group opened core and B profile datasets by cycle and direction.

    Converts a dict with argopy keys into ``cycle_datasets``, the input of
    :class:`~pysprof.sprof_builder.SProfBuilder`.

    Parameters
    ----------
    datasets : dict
        Opened core and B profile datasets, keys of ``af.ls_profiles()`` (not S, not aux),
        ex: ``{4: ds, "B4": ds, "4D": ds}``.

    Returns
    -------
    dict
        ``{(cycle_number, direction): {"core": ds | None, "b": ds | None}}``,
        ``None`` if the cycle has no file of this kind.
    """
    # ex : {4: ds, "B4": ds, "4D": ds}
    #      --> {(4, "A"): {"core": ds, "b": ds}, (4, "D"): {"core": ds, "b": None}}
    cycle_datasets: dict = {}
    for key, ds in datasets.items():
        cycle_number, direction, kind = argopy_key_to_internal(key)

        # first file seen for this cycle and direction : create its entry, no file yet
        group = (cycle_number, direction)
        if group not in cycle_datasets:
            cycle_datasets[group] = {"core": None, "b": None}

        # store the dataset (core or b)
        cycle_datasets[group][kind] = ds

    return cycle_datasets


# ----------------------------------------------------------------------
# 2) filtering and checks : which files and cycles are kept
# ----------------------------------------------------------------------


def normalize_cyc(cyc: int | str | list | None) -> list[int] | None:
    """Make sure that the requested cycles is a list of int.

    Parameters
    ----------
    cyc : int | str | list | None
        Cycles requested by the user. None means all cycles.

    Returns
    -------
    list[int] | None
    """
    if cyc is None:
        return None

    # make it look like a list if it is a string or int
    if isinstance(cyc, (int, str)):
        cyc = [cyc]

    # verify content of list is int
    return [int(c) for c in cyc]


def filter_profiles(available: dict, cyc: list[int] | None, descending: bool) -> dict:
    """Rmove the unwanted cycles and ignore synthetic and aux files from available dict

    Parameters
    ----------
    available : dict
        Profile files of the float, output of ``af.ls_profiles()``.
    cyc : list[int] | None
        Cycles requested by the user (output of ``normalize_cyc``). None means all cycles.
    descending : bool
        If False, descending profiles are ignored.

    Returns
    -------
    dict
        Same format as ``af.ls_profiles()``, only core and B files of the requested
        cycles and directions. Empty if nothing to process.

    Raises
    ------
    FileNotFoundError
        If the dict is empty (ex: WMO in the index but its files are not in the
        local GDAC copy). The whole float is abandoned.

    Warns
    -----
    UserWarning
        For each requested cycle without any core or B file (``check_requested_cycles``).

    Notes
    -----
    MATLAB equivalent: cycle numbers read from the names of the core (D, R) and B files
    of the profiles folder, S files are ignored :matsprof:`mono:process_one_float:L255-L273`
    """
    # ex : {3: path, "3D": path, "B3": path, "S3": path, "11aux": path}, cyc=[3], descending=False
    #      --> {3: path, "B3": path}
    filtered = {}
    for key, path in available.items():
        name = str(key)

        # ignore synthetic (S) and auxiliary files
        if name.startswith("S") or name.endswith("aux"):
            continue

        # keep only requested cycles and directions
        cycle_number, direction, _ = argopy_key_to_internal(key)  # kind not needed here
        if cyc is not None and cycle_number not in cyc:
            continue
        if direction == "D" and not descending:
            continue

        filtered[key] = path

    # warn if a requested cycle has no file to process (before the error below,
    # so that the user sees which requested cycles are missing)
    check_requested_cycles(cyc, filtered)

    # nothing to process : whole float abandoned
    if filtered == {}:
        raise FileNotFoundError("no profile file found --> abort all float process")
    
    return filtered


def check_requested_cycles(cyc: list[int] | None, filtered: dict) -> None:
    """Warn for each requested cycle without any core or B file to process.

    Parameters
    ----------
    cyc : list[int] | None
        Cycles requested by the user (output of ``normalize_cyc``). None means all cycles.
    filtered : dict
        Profile files to process, output of ``filter_profiles``.

    Warns
    -----
    UserWarning
        For each requested cycle not found. The other cycles are processed.
    """
    # all cycles requested : nothing to compare
    if cyc is None:
        return

    # cycles found in the files to process
    # ex : {23: path, "B1": path, "B23": path} --> {1, 23}
    found = set()
    for key in filtered:
        cycle_number, _, _ = argopy_key_to_internal(key)  # direction and kind not needed here
        found.add(cycle_number)

    # ex : cyc = [1, 23, 99] --> warning for cycle 99
    for cycle_number in cyc:
        if cycle_number not in found:
            message = f"cycle {cycle_number}: requested but no profile file found, not processed"
            warnings.warn(message, stacklevel=2)


def warn_missing_b_files(cycle_datasets: dict) -> None:
    """Warn for each cycle without B file of a BGC float (core-only cycle).

    Parameters
    ----------
    cycle_datasets : dict
        Profile datasets of the float,
        ``{(cyc, direction): {"core": ds | None, "b": ds | None}}``.

    Warns
    -----
    UserWarning
        For each core-only cycle of a BGC float (at least one cycle has a B file).
        The S-profile of this cycle is built from the core file only.

    Notes
    -----
    MATLAB equivalent:

    - BGC float flag (any B file in the profiles folder):
      :matsprof:`mono:process_one_float:L259-L264`
    - missing B file warning:
      :matsprof:`mono:ARGO_simplified_profile:L2124-L2137`
    """
    
    # warn for core-only cycles, only if the float is a BGC float
    # BGC float : at least one cycle has a B file
    is_bgc_float = False
    for files in cycle_datasets.values():  
        if files["b"] is not None:
            is_bgc_float = True
            break

    # for a BGC float, a cycle without B file is unexpected : warn
    if is_bgc_float:
        for key, files in cycle_datasets.items():
            cyc, direction = key  # ex : (23, "A")
            if files["b"] is None:
                message = (f"cycle {cyc}{direction}: no corresponding bio file found, "
                           "use only the core file")
                warnings.warn(message, stacklevel=2)
