# Data sources

Every dataset used: source, exact URL, access date, licence.

---

## Copernicus DEM GLO-30

- **What it is**: global Digital *Surface* Model, nominal 30 m. Includes
  buildings and vegetation. No bare-earth version exists.
- **Release**: Copernicus DEM 2021 release.
- **Source**: AWS Open Data public bucket `copernicus-dem-30m` (eu-central-1).
  No AWS account required. Files are Cloud-Optimized GeoTIFFs, so rasterio reads
  them over HTTPS without downloading the whole tile.
- **URL pattern**:
  `https://copernicus-dem-30m.s3.amazonaws.com/{tile}/{tile}.tif`
  where `tile = Copernicus_DSM_COG_10_N{lat:02d}_00_E{lon:03d}_00_DEM`,
  named after the tile's **south-west** corner (floor of lat/lon).
- **Tiles used**:
  - `Copernicus_DSM_COG_10_N56_00_E009_00_DEM` — Himmelbjerget, Dollerup, Rold Skov
  - `Copernicus_DSM_COG_10_N56_00_E010_00_DEM` — Mols
- **Accessed**: 2026-10-20 (first read), 2026-11-17 (screening run).
- **Native CRS**: EPSG:4326. Tile size 2400 x 3600. Cell size
  (0.000417°, 0.000278°): above 50°N, columns are spaced 1.5 arcseconds instead
  of 1, so at 56°N cells are roughly **26 m wide x 31 m tall**. "30 m" is nominal.
- **Vertical datum**: EGM2008.
- **nodata**: not declared in the file (`src.nodata` is `None`). Sea areas are
  stored as values near 0; ocean tiles do not exist at all.
- **Licence**: free for the general public under the Copernicus DEM licence
  terms. <https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM>
- **Citation**: Copernicus Digital Elevation Model (DEM) was accessed on
  2026-11-17 from <https://registry.opendata.aws/copernicus-dem>.
- **Registry entry**: <https://registry.opendata.aws/copernicus-dem/>

---

## Danmarks Højdemodel (DHM) — not yet downloaded

- **Provider**: Dataforsyningen (Danish Agency for Climate Data). Free account
  required.
- **Products**:
  - `DHM/Terræn` — Digital Terrain Model (bare earth), **0.4 m grid**
  - `DHM/Overflade` — Digital Surface Model, **0.4 m grid**
  Same LiDAR campaign. The 1.6 m grids belong to the older DHM-2007 and are not
  used.
- **Important**: there is **no native 2 m product**. Version C at 2 m and
  version B at 30 m are both produced here by aggregating the 0.4 m data with
  `Resampling.average`. That is a decision, recorded in DECISIONS.md.
- **Volume warning**: a 9 x 9 km buffered box at 0.4 m is roughly 500 million
  cells, about 2 GB as float32, per model — and two models are needed. Process
  windowed and aggregate early.
- **Vertical datum**: DVR90. The offset against GLO-30's EGM2008 is near
  constant over 5 km, so it does not affect slope or visibility, but it appears
  as a uniform offset in any direct A − B elevation difference.
- **Accessed**: not yet.

---

## Water and forest vectors — not yet downloaded

- **Candidates**: GeoDanmark, or OpenStreetMap.
- OSM changes daily, so the download date must be recorded here when taken.
- **Accessed**: not yet.

---

## Reference document

- **FM 5-33 Terrain Analysis**, HQ Department of the Army, 11 July 1990, with
  Change 1 of 8 September 1992. Approved for public release. Superseded by
  ATTP 3-34.80 (29 July 2010).
- Pages read:
  - Ch. 3 — <https://www.globalsecurity.org/military/library/policy/army/fm/5-33/ch3.pdf>
  - Ch. 6 — <https://www.globalsecurity.org/military/library/policy/army/fm/5-33/ch6.pdf>
  - Full OCR text — <https://archive.org/stream/milmanual-fm-5-33-terrain-analysis/fm_5-33_terrain_analysis_djvu.txt>
- Table values were read from OCR of scanned tables. Check each number against
  the PDF page before it goes into the report.
