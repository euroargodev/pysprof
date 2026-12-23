# sprof builders object definition 


import xarray as xr 
import warnings


class SProfBuilder:
    """ Builder of all cycles processed by pysprof

    Parameters
    ----------
    ...

    Attributes
    ----------
    ...

    Examples
    --------
    ...

    """

    def __init__(self, 
                 meta: xr.Dataset, 
                 ls_profiles: dict
                 ):
        # store inputs
        self.ds_meta = meta
        self.ls_profiles = ls_profiles

        # initialize attributes
        self.voff = None
        self.asc_cycles = None
        self.desc_cycles = None
        self.monodata = None
        self.multidata = None

    # TODO : deplace this functionality into sprof function. 
    # SProf gets only ds_meta valid and ls_profiles not None
    def check_meta(self,)-> None:
        """Check that the meta file exists.

        Raises
        ------
        FileNotFoundError
            If no meta file was found (``self.ds_meta`` is None).
            The whole float is abandoned.
        ValueError
            If no PARAMETER in meta file
            The whole float is abandoned.

        Notes
        -----
        MATLAB equivalent:

        - meta file existence, float abandoned:
          :matsprof:`mono:process_one_float:L249-L253`
        - meta file read, cycle abandoned (``synthfull = []``):
          :matsprof:`mono:ARGO_simplified_profile:L2449-L2484`
        """

        # MANDATORY : test meta file existence
        if self.ds_meta is None:
            raise FileNotFoundError("no meta file found --> abort all float process")

        # MANDATORY : PARAMETER field must be in meta file
        if "PARAMETER" not in self.ds_meta:
            raise ValueError("meta file does not contain PARAMETER --> abort all float process")




    # TODO : deplace this functionality into sprof function. 
    # same reason than check meta (to verify)
    def check_profiles(self, ls_profiles: dict) -> dict:
        """Remove cycles without any file and warn about missing B files.

        Parameters
        ----------
        ls_profiles : dict
            Profile datasets of the float,
            ``{(cyc, direction): {"core": ds | None, "b": ds | None}}``.

        Returns
        -------
        dict
            Same dict without the cycles where ``"core"`` and ``"b"`` are both None.

        Raises
        ------
        FileNotFoundError
            If no cycle is left (ex: WMO in the index but its files are not in the
            local GDAC copy). The whole float is abandoned.

        Warns
        -----
        UserWarning
            For each core-only cycle of a BGC float (at least one cycle has a B file).
            The S-profile of this cycle is built from the core file only.

        Notes
        -----
        MATLAB equivalent:

        - cycle processed only if a C or B file exists:
          ``process_one_float`` :mono:`L290-L303`
        - BGC float flag (any B file in the profiles folder):
          ``process_one_float`` :mono:`L259-L264`
        - missing B file warning:
          ``ARGO_simplified_profile`` :mono:`L2124-L2137`
        """
        # discard cycles without any file
        kept_profiles = {}
        for key, files in ls_profiles.items():
            if files["core"] is not None or files["b"] is not None:
                kept_profiles[key] = files
        ls_profiles = kept_profiles

        # nothing to process : whole float abandoned
        if not ls_profiles:
            raise FileNotFoundError("no profile file found --> abort all float process")

        # warn for core-only cycles, only if the float is a BGC float
        # BGC float : at least one cycle has a B file
        is_bgc_float = False
        for files in ls_profiles.values():
            if files["b"] is not None:
                is_bgc_float = True
                break

        # for a BGC float, a cycle without B file is unexpected : warn
        if is_bgc_float:
            for key, files in ls_profiles.items():
                cyc, direction = key  # ex : (23, "A")
                if files["b"] is None:
                    message = f"cycle {cyc}{direction}: no corresponding bio file found, use only the core file"
                    warnings.warn(message, stacklevel=2)

        return ls_profiles

    def compute_offset_by_parameter(self,)-> None:
        """ 
        """
        pass
        