⚠️ Work in progress, not ready for production.

# Sprof generator in Python

This Python library generates mono and multi-cycles synthetic BGC profiles from core and B mono-cycle data (local or remote). Synthetic profiles can be used in-memory or exported to Argo Netcdf CF compliant files to feed in your workflow (e.g. QC).

This Python library implements the official Coriolis GDAC procedure (see [Matlab implementation here](https://github.com/euroargodev/matsprof), a stand-alone version of the "nc_create_synthetic_profile" tool)

See http://doi.org/10.13155/55637 for details.

This module will be available in January 2027.


## Input data

pysprof reads its input files through [argopy](https://github.com/euroargodev/argopy)'s `ArgoFloat`.
All files of a float are read from a single local root that follows the GDAC tree
storage and contains the profile index:

```
<gdac_root>/
  ar_index_global_prof.txt
  dac/<dac>/<wmo>/
    <wmo>_meta.nc
    profiles/
      <R|D><wmo>_<cyc>[D].nc      # core profiles
      B<R|D><wmo>_<cyc>[D].nc     # B profiles
```

The tree can be incomplete: only the floats to process need to be copied, but the index is required.

To process newly qualified or calibrated files, copy the original tree into a working directory,
replace the files there, and use this directory as `gdac_root`.


## API Design

### Argopy integration

```python
from argopy import ArgoFloat
import pysprof  # registers the ArgoFloat.sprof accessor

af = ArgoFloat(6903091, host="/path/to/gdac_root")

# Create the mono-cycle synthetic profiles in memory:
sprofs = af.sprof(cyc=None,          # int | list[int] | None (None: all cycles)
                  descending=True)   # False: ascending profiles only
```


### Standalone library

```python
from pysprof import sprof

sprofs = sprof(gdac_root: Path,      # local GDAC copy, see "Input data"
               wmo: int,
               cyc: int | list[int] | None = None,
               descending: bool = True)

# equivalent to: ArgoFloat(wmo, host=gdac_root).sprof(cyc, descending)
```


### Result: `SProfBuilder`

Both entry points return the same object.

```python
# mono-cycle datasets, one per cycle and direction
# keys follow the argopy convention for synthetic (S) profile files:
# all strings, "S" prefix, "D" suffix for descending profiles
sprofs.monodata    # {"S1": xr.Dataset, "S1D": xr.Dataset, ..., "SN": xr.Dataset}

# multi-cycle dataset, built from the mono-cycle datasets
sprofs.concat()    # -> xr.Dataset, also stored in sprofs.multidata
sprofs.multidata   # xr.Dataset (None until concat() is called)

# multi-cycle dataset can be generated using mono-cycle S-PROF files already generated
# (integration in the API to be defined)
sprofs.concat(wmo_sprof_input_dir: Path | None = None)  # -> xr.Dataset, also stored in sprofs.multidata

# export to NetCDF
sprofs.export_to_netcdf(output_dir: Path | None = None, multi=False) -> None      # one S-PROF file per cycle and direction
sprofs.export_to_netcdf(output_dir: Path | None = None, multi=True) -> None       # one multi-cycle file (from sprofs.multidata)
```

Files are written with `netCDF4` (not `xr.Dataset.to_netcdf`), to keep fine control over the Argo output format.

`SProfBuilder` only receives already opened `xr.Dataset` objects and does not depend on argopy.
Other input sources (e.g. folders or datasets overriding part of the GDAC tree) could be added later,
upstream of `SProfBuilder`.


### Errors

| Case | Error |
|---|---|
| `ar_index_global_prof.txt` missing in `gdac_root` | `GdacPathError` (argopy) |
| `wmo` not in the index nor in the `dac/` folders | `ValueError` (argopy) |
| `<wmo>_meta.nc` missing | `FileNotFoundError` |
| no core or B profile found for the requested cycles | `FileNotFoundError` |


### CLI

```bash
# multi-cycle:
sprof make --gdac-root="/path/to/gdac_root" --wmo=6903091 --dest="/my_floats/6903091"

# mono-cycle:
sprof make --gdac-root="/path/to/gdac_root" --wmo=6903091 --cyc=12 --dest="/my_floats/6903091/profiles"
```
