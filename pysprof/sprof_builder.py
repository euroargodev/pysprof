# sprof builders object definition 


import xarray as xr


class SProfBuilder:
    """Builder of the synthetic profiles of one float, all cycles.

    Receives the meta dataset and the profile datasets of the float, already
    selected (by ``af.sprof``). Everything it receives is meant to be processed.
    The builder checks that its inputs have what it needs (:meth:`check_meta`).
    Use :meth:`run` to build and process in one call.

    Parameters
    ----------
    meta : xr.Dataset
        Meta dataset of the float
    cycle_datasets : dict
        Profile datasets of the float, grouped by cycle and direction,
        ``{(cyc, direction): {"core": ds | None, "b": ds | None}}``,
        ex: ``{(1, "A"): {"core": None, "b": ds}, (23, "D"): {"core": ds, "b": ds}}``.
        Direction is ``"A"`` (ascending) or ``"D"`` (descending).

    Attributes
    ----------
    ds_meta : xr.Dataset
        Meta dataset of the float (input ``meta``).
    cycle_datasets : dict
        Profile datasets of the float (input ``cycle_datasets``).
    voff : None
        Vertical offset per parameter. TODO: computed by
        ``compute_offset_by_parameter``.
    monodata : dict[str, xr.Dataset] | None
        Final synthetic dataset of each cycle, keys as argopy S files,
        ex: ``{"S1": ds, "S1D": ds, ..., "S23": ds}``. TODO: filled by the
        processing of the cycles.
    multidata : None
        Multi-cycle dataset. TODO: built by ``concat``.

    Raises
    ------
    ValueError
        If the meta has no ``PARAMETER`` field (see :meth:`check_meta`).

    Notes
    -----
    Current state: the builder only stores its inputs. TODO: processing of the
    cycles (``_process``), vertical offsets, ``concat`` and export.
    """

    def __init__(self, 
                 meta: xr.Dataset, 
                 cycle_datasets: dict
                 ):
        # store inputs
        self.ds_meta = meta
        self.cycle_datasets = cycle_datasets

        # initialize attributes
        self.voff = None
        # final synthetic dataset of each cycle, keys as argopy S files
        # ex : {"S1": ds, "S1D": ds, "S2": ds, ..., "S23": ds}
        self.monodata: dict[str, xr.Dataset] | None = None
        self.multidata = None

        # check that the inputs have what the builder needs
        self.check_meta()

    def check_meta(self) -> None:
        """Check that the meta dataset has the fields needed by the builder.

        Raises
        ------
        ValueError
            If the meta has no ``PARAMETER`` field. The whole float is abandoned.

        Notes
        -----
        Not checked here by MATLAB: ``PARAMETER`` is read without condition for each cycle,
        so every cycle fails and no S-profile is produced
        :matsprof:`mono:ARGO_simplified_profile:L2816`
        """
        if "PARAMETER" not in self.ds_meta:
            raise ValueError("meta file does not contain PARAMETER --> abort all float process")

    @classmethod
    def run(cls, meta: xr.Dataset, cycle_datasets: dict) -> "SProfBuilder":
        """Build the SProfBuilder and process all cycles."""
        builder = cls(meta, cycle_datasets)
        # TODO : builder._process()
        return builder

    def compute_offset_by_parameter(self,)-> None:
        """ 
        TODO
        """
        pass
        