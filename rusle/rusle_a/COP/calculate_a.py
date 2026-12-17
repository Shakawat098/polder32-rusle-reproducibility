import numpy as np, pandas as pd, rasterio, geopandas as gpd
from rasterio.features import rasterize
from scipy.stats import wilcoxon, spearmanr

# ---- 5.1 load and check ----
def read(path):
    with rasterio.open(path) as s:
        a = s.read(1, masked=True).astype("float64").filled(np.nan)
        return a, (s.shape, s.transform, s.crs)

mask, grid = read("../common_terrestrial_mask.tif")
mask = mask == 1

def load(path):
    a, g = read(path)
    assert g[0] == grid[0] and g[1].almost_equals(grid[1]) and g[2] == grid[2], path
    assert not np.isnan(a[mask]).any(), path
    return a

LS = load("LS_final_COP30.tif")
K = {"EPIC": load("../K_factor_SI_30m.tif"),
     "Stewart": load("../K_factor_B_stewart_30m.tif")}
C = {y: load(f"../C_epoch_{y}_vdk.tif") for y in (2015, 2020, 2025)}

# ---- 5.2 zones ----
z = gpd.read_file("../zones94.shp")
if z.crs is None:
    z = z.set_crs(grid[2])
z = z.to_crs(grid[2]).reset_index(drop=True)
zid = rasterize(((g, i+1) for i, g in enumerate(z.geometry)),
                out_shape=grid[0], transform=grid[1], fill=0, dtype="int32")

ex = {f"ZONE_{i:04d}" for i in [5,32,49,63,75,85,87,88,91,93,94]}
keep = [(i+1, name) for i, name in enumerate(z.zone_id) if name not in ex]
cells = [mask & (zid == i) for i, _ in keep]
print("zones:", len(keep), "first zone cells:", cells[0].sum())

# ---- 5.3 A ----
R = {2015: 22067, 2020: 14089, 2025: 17636}
out = pd.DataFrame({"zone_id": [n for _, n in keep],
                    "n_cells": [c.sum() for c in cells]})
for k in K:
    for y in R:
        A = R[y] * K[k] * LS * C[y]
        out[f"A_{k}_{y}"] = [A[c].mean() for c in cells]
out.to_csv("zone_A_epochs_v2.csv", index=False)
print(out.filter(like="A_").agg(["mean","median","min","max"]).T)
print(out.iloc[0])

# ---- 5.4 epoch comparison ----
for k in K:
    for a, b in [(2015,2020), (2020,2025), (2015,2025)]:
        x, y = out[f"A_{k}_{a}"], out[f"A_{k}_{b}"]
        print(k, a, b, "change %:", round(100*(y.mean()/x.mean()-1), 1),
              "lower:", (y < x).sum(), "p:", wilcoxon(x, y).pvalue,
              "rho:", round(spearmanr(x, y)[0], 2))

# ---- 5.5 variance shares ----
for k in K:
    for y in R:
        with np.errstate(divide="ignore", invalid="ignore"):
            logs = {"K": np.log(K[k]), "LS": np.log(LS), "C": np.log(C[y])}
        f = {n: np.array([v[c].mean() for c in cells]) for n, v in logs.items()}
        total = sum(f.values())
        print(k, y, {n: round(float(100*np.cov(v, total)[0,1]/np.var(total, ddof=1)), 1)
                     for n, v in f.items()})
for k in K:
    tops = [set(out.nlargest(17, f"A_{k}_{y}").zone_id) for y in R]
    common = set.intersection(*tops)
    print(k, "top in all epochs:", len(common), sorted(common))
for y in R:
    a = set(out.nlargest(17, f"A_EPIC_{y}").zone_id)
    b = set(out.nlargest(17, f"A_Stewart_{y}").zone_id)
    print(y, "EPIC-Stewart shared:", len(a & b))