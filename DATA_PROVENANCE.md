# Data provenance

This bundle contains a mix of source inputs and project-derived data. This inventory does not replace the manuscript's formal citations.

| Bundled content | Role | Provenance and scope |
|---|---|---|
| `data/rainfall/polder32_chirps_daily_2015_2025.csv` | Daily precipitation used for R | CHIRPS v2 daily rainfall extract; the CSV is bundled. The extraction script is in the same folder. |
| `data/dem/COP30_30m_32645.tif` | Copernicus GLO-30 DEM crop | Source DEM crop used by the project; see the required attribution in `DATA_LICENSES.md`. |
| `data/dem/FABDEM_30m_32645.tif` | FABDEM DEM crop | Source DEM crop used by the project; see licensing and attribution notes in `DATA_LICENSES.md`. |
| `data/soil/k_factor_data_extraction.js` | SoilGrids extraction workflow | Script for the soil-property extraction; upstream source rasters/downloads are not included. |
| `rusle/r_factor/out_R/R_annual.csv`, `rusle/c_factor/R_season_weights.csv` | R values and seasonal weights | Project-derived rainfall erosivity summaries calculated from the bundled daily rainfall input. |
| `rusle/rusle_a/K_factor_*.tif` | K alternatives | Project-derived rasters based on SoilGrids properties; raw SoilGrids layers are not bundled. |
| `rusle/ls_factor/`, `rusle/rusle_a/` | LS factors and diagnostics | Project-derived terrain products. Both DEM crops are bundled, but not every intermediate processing artifact. |
| `rusle/c_factor/out_C_monthly/` | Annual/epoch C-factor rasters | Derived project C products. |
| `rusle/c_factor/L8only_monthly_epoch_*.tif` | Monthly NDVI and valid-observation composites | Derived Landsat composites used by the water-mask rerun. Original Landsat scenes and full preprocessing history are not included. |
| `rusle/c_factor/WFREQ_all_2014_2025.tif`, masks, zones, and canal files | Analysis domain and exclusions | Project-derived spatial masks and features. |
| `rusle/analysis/` | Sensitivity tables and supporting layers | Project analysis outputs; scripts to rerun the listed sensitivity tests are under `code/`. |

The bundle is not a complete raw-data-to-final-paper pipeline. Confirm all upstream terms and required credits before redistributing the files; see `DATA_LICENSES.md`.
