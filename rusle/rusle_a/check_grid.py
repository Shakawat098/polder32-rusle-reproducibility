import numpy as np, pandas as pd, rasterio, geopandas as gpd
from rasterio.features import rasterize

def read(path):
    with rasterio.open(path) as s:
        a = s.read(1, masked=True).astype("float64").filled(np.nan)
        return a, (s.shape, s.transform, s.crs)

mask, grid = read("common_terrestrial_mask.tif")
mask = mask == 1

def load(path):
    a, g = read(path)
    assert g[0] == grid[0] and g[1].almost_equals(grid[1]) and g[2] == grid[2], path
    print(path, "missing in mask:", np.isnan(a[mask]).sum(),
          "min/max:", np.nanmin(a[mask]), np.nanmax(a[mask]))
    return a

LS = load("LS_30m_master_v2.tif")
K = {"EPIC": load("K_factor_SI_30m.tif"),
     "Stewart": load("K_factor_B_stewart_30m.tif")}
C = {y: load(f"C_epoch_{y}_vdk.tif") for y in (2015, 2020, 2025)}