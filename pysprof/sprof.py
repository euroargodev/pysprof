# sprof object definition 


import xarray as xr 


class SProf:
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
                 meta: xr.Dataset | None, 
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
          ``process_one_float`` :mono:`L249-L253`
        - meta file read, cycle abandoned (``synthfull = []``):
          ``ARGO_simplified_profile`` :mono:`L2449-L2484`
        - no ``PARAMETER`` in meta file, every cycle fails:
          ``ARGO_simplified_profile`` :mono:`L2818`
        """

        # MANDATORY : test meta file existence
        if self.ds_meta is None:
            raise FileNotFoundError("no meta file found --> abort all float process")

        # MANDATORY : PARAMETER field must be in meta file
        if "PARAMETER" not in self.ds_meta:
            raise ValueError("meta file does not contain PARAMETER --> abort all float process")


    def check_profiles(self,)-> None:
        """
        """
        pass

    def compute_offset_by_parameter(self,)-> None:
        """ 
        """
        pass
        