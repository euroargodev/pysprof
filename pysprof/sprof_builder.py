# sprof builders object definition 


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
        # final synthetic dataset of each cycle, keys as argopy S files
        # ex : {"S1": ds, "S1D": ds, "S2": ds, ..., "S23": ds}
        self.monodata: dict[str, xr.Dataset] | None = None
        self.multidata = None

    @classmethod
    def run(cls, meta: xr.Dataset, ls_profiles: dict) -> "SProfBuilder":
        """Build the SProfBuilder and process all cycles."""
        builder = cls(meta, ls_profiles)
        # TODO : builder._process()
        return builder

    def compute_offset_by_parameter(self,)-> None:
        """ 
        """
        pass
        