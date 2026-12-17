# Polder 32 RUSLE reproducibility bundle

This repository is a paper-specific release bundle assembled from the larger working project. It contains model inputs/derived factors, selected analysis code, and supporting outputs. The manuscript and supplementary document are not included in this folder.

## Contents

- `code/`: Python scripts for the water-frequency mask, grid, and temporal-support sensitivity calculations, plus a runner and manifest generator.
- `data/`: Polder boundary, cropped FABDEM and Copernicus DEM files, CHIRPS daily rainfall input, and extraction scripts for rainfall and SoilGrids.
- `rusle/`: derived RUSLE factors, masks, zones, and calculated sensitivity tables.
- `DATA_PROVENANCE.md`: what the bundled inputs represent and which upstream data are absent.
- `DATA_LICENSES.md`: attribution and licensing notes to check before redistribution.
- `MANIFEST.csv`: file inventory and SHA-256 hashes. Regenerate it with `python code/make_manifest.py` after any file changes.

## Running the sensitivity scripts

The scripts were prepared with Python 3.14.7 and the versions in `requirements.txt`.

From this directory:

```powershell
python code/run_strict50_watermask.py
python code/run_grid_sensitivity.py
python code/run_temporal_support.py
```

Or run them in sequence:

```powershell
python code/run_all.py
```

The scripts use relative paths within this bundle and write regenerated sensitivity outputs below `rusle/analysis/`. The bundle does not include the original Landsat scenes or all upstream preprocessing inputs, so it is not a complete raw-data-to-paper pipeline. Review outputs and compare them with supplied tables before citing the bundle as reproducing the paper.

## Before making the repository public

Confirm you have rights to redistribute every bundled raster, shapefile, and derived product. In particular, FABDEM has non-commercial/share-alike terms and Copernicus GLO-30 has a required source notice; details are in `DATA_LICENSES.md`. The repository currently has no project-level `LICENSE` or `CITATION.cff`, and no DOI or public archive URL. Decide and document a license for your own code and original outputs without overriding upstream data conditions. Add citation metadata once author names and the publication details are final.

For a persistent citation, connect the GitHub repository to Zenodo and archive a reviewed GitHub release. Add the resulting DOI to the manuscript's data/code availability statement only after the Zenodo record is published.

FABDEM attribution
The FABDEM data in this repository are derived from FABDEM by Hawker and Neal, University of Bristol, under CC BY-NC-SA 4.0.
Source and license: https://research-information.bris.ac.uk/en/datasets/fabdem-v1-2/
The FABDEM data and adaptations are shared under CC BY-NC-SA 4.0. Commercial reuse is not permitted under this license.

Copernicus DEM attribution
Produced using Copernicus WorldDEM-30 © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.
