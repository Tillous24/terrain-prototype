import numpy as np
import rasterio
from rasterio.transform import from_origin
from rasterio.warp import transform as warp_xy

CRS = "EPSG:25832"
RES = 30.0
SIZE = 4980.0

STUDY_CENTER = dict(lon=9.68, lat=56.10)  # Himmelbjerget

def box_bounds(lon, lat):
    xs, ys = warp_xy("EPSG:4326", CRS, [lon], [lat])
    cx = round(xs[0] / RES) * RES
    cy = round(ys[0] / RES) * RES
    half = SIZE / 2
    return cx - half, cy - half, cx + half, cy + half  # xmin, ymin, xmax, ymax

def grid_for(bounds, res):
    #Return (transform, height, width) for these bounds at this cell size
    xmin, ymin, xmax, ymax = bounds
    width = round((xmax - xmin) / res)
    height = round((ymax - ymin) / res)
    if not (np.isclose(width * res, xmax - xmin)
            and np.isclose(height * res, ymax - ymin)):
        raise ValueError(f"bounds {bounds} are not a whole number of {res} m cells")
    return from_origin(xmin, ymax, res, res), height, width