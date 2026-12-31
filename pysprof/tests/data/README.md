# Test data

## Source

The files in `mini_gdac/` are an unmodified copy of a few files of the Argo
Global Data Assembly Centre (GDAC), node CORIOLIS, as published on the GDAC.
Source : Argo GDAC (https://doi.org/10.17882/42182)

## Content of `mini_gdac/`

Float 6901580 (BGC float, DAC coriolis):

| File | `DATE_UPDATE` | Used for |
|---|---|---|
| `6901580_meta.nc` | 2026-08-01 | meta file |
| `profiles/D6901580_004.nc` + `profiles/BD6901580_004.nc` | 2023-09-15 / 2026-08-07 | cycle 4 ascending, core + B |
| `profiles/D6901580_004D.nc` + `profiles/BD6901580_004D.nc` | 2023-09-15 / 2026-08-07 | cycle 4 descending, core + B |
| `profiles/D6901580_005.nc` | 2023-09-15 | cycle 5 ascending, core only (no B file) |
| `profiles/SD6901580_004.nc` | 2026-08-07 | cycle 4 ascending, S file of reference for comparison |

`ar_index_global_prof.txt` is the GDAC profile index (update of 2026-12-18),
reduced to its header and to the lines of the core files above: argopy needs
the float in the index to find its DAC.

## Storage

These files are stored in git for now.