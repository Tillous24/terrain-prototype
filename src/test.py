import glob
import rasterio

tiles = sorted(glob.glob("data/raw/terraen/*.tif"))
print(len(tiles), "tiles")
with rasterio.open(tiles[0]) as src:
    print(tiles[0])
    print(src.crs, src.shape, src.res, src.nodata, src.dtypes)