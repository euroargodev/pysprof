# sprof object definition 


import xarray as xr 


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
        pass

    # TODO : deplace this functionality into sprof function. 
    # same reason than check meta (to verify)
    def check_profiles(self,)-> None:
        """
        """
        pass

    def compute_offset_by_parameter(self,)-> None:
        """ 
        """
        pass
        