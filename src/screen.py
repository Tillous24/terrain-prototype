#source .venv/Scripts/activate
import math
import rasterio
from rasterio.warp import transform as warp_xy
import numpy as np
from rasterio.transform import from_origin
from rasterio.warp import reproject, Resampling
import matplotlib.pyplot as plt
from rasterio.transform import rowcol
from pathlib import Path


#Coordinates
AGRI = dict(lon=10.5304, lat=56.2289)   # Agri Bavnehøj (Google gives lat, lon!)
HIMMELBJERGET = dict(lon=9.68, lat=56.10) # Himmelbjerget




def glo30_url(lon, lat):
    tile = (f"Copernicus_DSM_COG_10_N{math.floor(lat):02d}_00_"
             f"E{math.floor(lon):03d}_00_DEM")
    return f"https://copernicus-dem-30m.s3.amazonaws.com/{tile}/{tile}.tif"

url = glo30_url(**AGRI)


#Cell height calculation
#We create an empty 166 × 166 grid in metres, then for each of its cells ask “what height is the ground here?” and look the answer up in the GLO-30 tile
def read_box(lon, lat):
    xmin, ymin, xmax, ymax = box_bounds(lon, lat)
    n = int(SIZE / RES)
    dst = np.full((n, n), np.nan, dtype=np.float32)
    dst_transform = from_origin(xmin, ymax, RES, RES)
    with rasterio.open(glo30_url(lon, lat)) as src:
        reproject(
            source=rasterio.band(src, 1),
            destination=dst,
            dst_transform=dst_transform,
            dst_crs=CRS,
            dst_nodata=np.nan,
            resampling=Resampling.bilinear,
        )
    return dst

def box_bounds(lon, lat):
    # Transform lon/lat to CRS and round to nearest RES
    xs, ys = warp_xy("EPSG:4326", CRS, [lon], [lat])
    cx = round(xs[0] / RES) * RES
    cy = round(ys[0] / RES) * RES
    half = SIZE / 2
    return cx - half, cy - half, cx + half, cy + half   # xmin, ymin, xmax, ymax

with rasterio.open(url) as src:
    print("CRS      ", src.crs)
    print("size     ", src.width, "x", src.height)
    print("cell size", src.res)
    print("bounds   ", src.bounds)
    print("nodata   ", src.nodata)

CRS = "EPSG:25832" #EPSG:25832 flattens a strip of the Earth onto a grid in metres
RES = 30.0
SIZE = 4980.0 #4980.0/30=166




dem = read_box(**AGRI)

print(url)


dem = read_box(10.53040000, 56.22890000)
print(dem.shape, "NaNs:", np.isnan(dem).sum(),
      "min:", np.nanmin(dem), "max:", np.nanmax(dem))


def  slope_percentage(dem):
    dz_drow, dz_dcol = np.gradient(dem, RES)
    return np.hypot(dz_drow, dz_dcol) * 100

slope = slope_percentage(dem)

land = dem > 1.0

print("sea share :", round(1 - land.mean(), 3))
print("p95 slope :", np.percentile(slope[land], 95))
print("p99 slope :", np.percentile(slope[land], 99))
print("max slope :", slope[land].max())
print("> 15 %    :", (slope[land] > 15).mean())
print("> 45 %    :", (slope[land] > 45).mean())

CANDIDATES = {
    "mols_agri":       dict(lon=10.5304, lat=56.2289),
    "himmelbjerget":   dict(lon=9.68,    lat=56.10),
    "dollerup_bakker": dict(lon=9.35,    lat=56.40),
    "rold_skov":       dict(lon=9.84,    lat=56.80),
}

def screen(lon, lat):
    dem = read_box(lon, lat)
    slope = slope_percentage(dem)
    land = dem > 1.0
    s = slope[land]
    stats = {
        "sea":    1 - land.mean(),
        "relief": np.nanmax(dem) - np.nanmin(dem),
        "p95":    np.percentile(s, 95),
        "p99":    np.percentile(s, 99),
        "gt15":   (s > 15).mean(),
        "gt45":   (s > 45).mean(),
    }
    return stats, dem, slope

#for name, pos in CANDIDATES.items():
    r, dem, slope = screen(**pos)
    print(f"{name:<16} sea {r['sea']:5.1%}  relief {r['relief']:4.0f} m  "
          f"p95 {r['p95']:5.1f}  p99 {r['p99']:5.1f}  "
          f">15 {r['gt15']:6.1%}  >45 {r['gt45']:6.2%}")

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4))
    a1.imshow(dem); a1.set_title(f"{name} height")
    a2.imshow(slope, vmin=0, vmax=50, cmap="magma")
    a2.contour(slope, levels=[45], colors="cyan")
    a2.set_title("slope %")
    fig.savefig(f"figures/screen_{name}.png", dpi=120, bbox_inches="tight")
    plt.close(fig)

t = from_origin(500000, 6000000, 30, 30)
print(t)
print()
print("a (cell width) :", t.a)
print("e (cell height):", t.e)
print("c, f (origin)  :", t.c, t.f)
print()
print("cell (0,0) top-left corner:", t * (0, 0))
print("cell (0,0) centre         :", t * (0.5, 0.5))
print("cell (1,0) top-left corner:", t * (0, 1))
print(rowcol(t, 500100, 5999900))

Path("data/interim").mkdir(parents=True, exist_ok=True)

xmin, ymin, xmax, ymax = box_bounds(**HIMMELBJERGET)
transform = from_origin(xmin, ymax, RES, RES)

profile = {
    "driver": "GTiff",
    "height": dem.shape[0],
    "width": dem.shape[1],
    "count": 1,
    "dtype": "float32",
    "crs": CRS,
    "transform": transform,
    "nodata": np.nan,
    "compress": "deflate",
}

with rasterio.open("data/interim/himmelbjerget_glo30.tif", "w", **profile) as dst:
    dst.write(dem, 1)

with rasterio.open("data/interim/himmelbjerget_glo30.tif") as src:
    back = src.read(1)
    print(src.crs, src.shape, src.res)
    print("identical:", np.array_equal(back, dem, equal_nan=True))
    print(src.bounds)

from grid import box_bounds, grid_for, STUDY_CENTER

b = box_bounds(**STUDY_CENTER)
print(b)
print(grid_for(b, 30.0)[1:])   # (height, width)
print(grid_for(b, 2.0)[1:])
print(grid_for((0, 0, 5000, 5000), 30.0))   # should raise