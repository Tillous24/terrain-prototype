# Decisions

Every chosen number, with one line of reasoning, recorded when it was chosen.
This file becomes the method chapter.

---

## Environment

- Python <FILL IN: output of `python --version`>, rasterio <FILL IN>, GDAL <FILL IN>.
  Windows, venv + pip. Recorded because geospatial defaults change between releases.
- Random seed 42 wherever sampling is used.

## Coordinate system

- All processing in **EPSG:25832** (ETRS89 / UTM zone 32N).
  Metric, and the native CRS of the Danish data. Slope cannot be computed on
  GLO-30's native EPSG:4326, whose cells at 56°N are ~26 m wide and ~31 m tall.

## Grid

- Study box **4980 m** square, not 5000 m. 4980 / 30 = 166 and 4980 / 2 = 2490,
  both exact. 5000 / 30 = 166.67, which would give 167 cells in one dataset and
  166 in another, so no two maps could align.
- Box origin snapped to a 30 m lattice (`round(x / 30) * 30`), so any box and any
  dataset share one lattice.
- `grid_for()` in `src/grid.py` refuses bounds that are not a whole number of
  cells, so the 5000 m trap cannot recur silently.
- `assert_aligned()` compares CRS, shape and transform of two rasters and is
  called after every warp. Transforms compared with `almost_equals(precision=1e-6)`,
  since floating-point arithmetic rarely produces exactly equal numbers.
- Processing will run on a buffered box and be clipped to the study box at the
  end, because slope needs neighbours and viewsheds need terrain outside the
  study area to block sight. Buffer size: <FILL IN at Lesson 3, must also be a
  multiple of 30 m>.

## Resampling

| Data | Going coarser | Going finer |
|---|---|---|
| Elevation | `average` | `bilinear` |
| Categories | `mode` / `near` | `near` |

- GLO-30 to the 30 m grid uses **bilinear**: source and target cells are close in
  size (~26 x 31 m to 30 x 30 m) and the data is continuous.
- DHM 0.4 m to 2 m and to 30 m will use **average**, because many small cells
  collapse into one large one. Bilinear would sample rather than aggregate.
- `nearest` is never used for elevation: it produces blocky jumps that create
  false slope edges.

---

## Test area

Four candidates screened on Copernicus GLO-30 (30 m, EPSG:25832, 4980 m box),
2026-11-17. Slope in percent; sea excluded with a `DEM > 1.0 m` mask.

| Area | Centre (lon, lat) | Relief | p95 | p99 | >15% | >45% |
|---|---|---|---|---|---|---|
| Mols (Agri Bavnehøj) | 10.5304, 56.2289 | 133 m | 26.6 | 36.9 | 23.3% | 0.19% |
| **Himmelbjerget** | **9.68, 56.10** | **163 m** | **32.1** | **44.5** | **31.5%** | **0.93%** |
| Dollerup Bakker | 9.35, 56.40 | 74 m | 22.0 | 36.8 | 12.4% | 0.44% |
| Rold Skov | 9.84, 56.80 | 122 m | 25.3 | 33.5 | 23.6% | 0.07% |

**Chosen: Himmelbjerget**, centre (9.68, 56.10), bounds
(539820, 6214920, 544800, 6219900) in EPSG:25832. Highest relief and the largest
share of land above 45%, and its steep ground forms connected valley-side arcs
rather than isolated cells.

A centre shifted south to reduce lake coverage, (9.70, 56.08), was tested and
gave only 0.65% above 45%: it pushed the main ridge into the corner of the box.
The original centre was kept.

**Rejected:**

- **Rold Skov** — the *lowest* NO-GO share despite dense forest. Its slope map
  shows a uniform fine speckle across the whole box, consistent with canopy
  texture in a surface model rather than terrain. Rejected to keep canopy
  artefacts out of the mobility comparison.
- **Dollerup Bakker** — lowest relief, and much of its steep ground follows the
  Hald Sø shoreline, where the DEM drops to the water surface. Not slope a
  vehicle would meet.
- **Mols** — about 50 cells above 45%, scattered and too few to compare on.

**First candidate centre for Mols was discarded**: centred at (10.57, 56.23) the
box was roughly 40% sea, which flattened every statistic. Moved to Agri
Bavnehøj. Lesson recorded: inspect a raster visually before trusting its summary
statistics.

**Known limitations of the screening**

- GLO-30 is a surface model, so all four figures carry canopy bias. Not
  corrected; the DHM ground model quantifies it at Lesson 2.
- The sea mask threshold of 1.0 m is a judgement call, not a sourced value.
- Lakes above 1 m (Hald Sø ≈ 40 m, Julsø) are not removed by that mask.

**Consequence for the method:** NO-GO is under 1% of land even at the best site,
so the comparison is severely class-imbalanced. Metrics must report the
dangerous error (reference NO-GO classified GO) as a separate count, not an
overall agreement percentage.

---

## Doctrine rules (FM 5-33, 1990)

Full analysis with page references: see the FM 5-33 rules doc.

- **Slope in percent**, not degrees (p. 1-2). 45% ≈ 24.2°.
- **NO-GO above 45%** (p. 1-15; Tables 6-1 and 6-2). This is the maximum
  off-road gradability of the M113, M60A1 and M109. It is not universal: the M1
  is 53%, the M35A2 truck 30%.
- **Vehicle: <FILL IN — M113-class assumed, not yet confirmed>.** The 45%
  threshold is meaningless without a declared vehicle.
- **F1 values taken as printed in Table 6-2**: 34.80, 30.80, 24.00, 15.00, 6.00
  for map units A–E. Unit D prints 15.00; the formula gives 16.00 for a 25%
  midpoint, and the table's own F1/2 column (15.52 = 16.00 × 0.97) is consistent
  with 16.00. The printed value is used, and the discrepancy is noted here so it
  is clear it was checked rather than missed.
- **NO-GO threshold set at 45%**, following Table 6-2 map unit F. Running
  Table 6-5's speed classes on F1 alone would instead put NO-GO at 43.13% for
  the M113. The manual supports both; the printed table was followed for
  consistency with the F1 values above.
- **The earlier 15% SLOW-GO boundary was unsourced and has been dropped.**
  FM 5-33 has no slope-only SLOW-GO class: six slope map units (0–3, 3–10,
  10–20, 20–30, 30–45, >45%) and five speed classes.
- **Open water is NO-GO** (p. 3-1; Tables 6-2 and 6-5).
- **Forest treated as at least SLOW-GO — a prototype simplification with no
  FM 5-33 basis.** The manual computes a vegetation factor from stem spacing,
  stem diameter, vehicle width, turning radius and override diameter; stem
  metrics are not available from open Danish data. In the manual's own worked
  example four of seven forest stands come out NO-GO, so this rule is likely
  optimistic.
- **Scale caveat.** FM 5-33 maps slope from 1:50,000 contour maps, standardised
  on a 20 m contour interval, and counts smaller steep features only as
  obstacles at least 1.5 m high and 250 m long. A single 2 m cell above 45% is
  not a NO-GO area in the manual's sense. Part of any 30 m vs 2 m disagreement
  is therefore the rule being applied below its design scale, not an error in
  the free data.
- **Factors not implemented**: F2 slope-intercept frequency, F3 vegetation
  proper, F4 soil strength, F5 surface roughness, linear obstacles, dissected
  terrain, built-up areas. The prototype implements the terrain factors
  derivable from elevation data only.

### Still open

- [ ] Confirm the vehicle.
- [ ] Observer height, target height, maximum sight range, observer placement
      rule and count — FM 5-33 gives none of these; another source is needed.
- [ ] Keep the forest rule as a declared simplification, or drop forest from the
      mobility layer?
- [ ] `all_touched` True or False when rasterising water and forest — the choice
      changes the 30 m result on narrow streams.
- [ ] Cross-resolution comparison method: upsample 30 m to 2 m (headline), or
      aggregate 2 m to 30 m as a NO-GO fraction (secondary).
