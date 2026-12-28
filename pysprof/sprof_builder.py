# sprof builders object definition 


import xarray as xr


class SProfBuilder:
    """Builder of the synthetic profiles of one float, all cycles.

    Receives the meta dataset and the profile datasets of the float, already
    selected and checked (by ``af.sprof``). Everything it receives is
    meant to be processed. Use :meth:`run` to build and process in one call.

    Parameters
    ----------
    meta : xr.Dataset
        Meta dataset of the float
    ls_profiles : dict
        Profile datasets of the float, grouped by cycle and direction,
        ``{(cyc, direction): {"core": ds | None, "b": ds | None}}``,
        ex: ``{(1, "A"): {"core": None, "b": ds}, (23, "D"): {"core": ds, "b": ds}}``.
        Direction is ``"A"`` (ascending) or ``"D"`` (descending).

    Attributes
    ----------
    ds_meta : xr.Dataset
        Meta dataset of the float (input ``meta``).
    ls_profiles : dict
        Profile datasets of the float (input ``ls_profiles``).
    voff : None
        Vertical offset per parameter. TODO: computed by
        ``compute_offset_by_parameter``.
    monodata : dict[str, xr.Dataset] | None
        Final synthetic dataset of each cycle, keys as argopy S files,
        ex: ``{"S1": ds, "S1D": ds, ..., "S23": ds}``. TODO: filled by the
        processing of the cycles.
    multidata : None
        Multi-cycle dataset. TODO: built by ``concat``.

    Notes
    -----
    Current state: the builder only stores its inputs. TODO: processing of the
    cycles (``_process``), vertical offsets, ``concat`` and export.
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
        TODO
        """
        pass
        