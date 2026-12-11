# CLAUDE.md — Terrain prototype, MSc preparation project (UCPH)

Read this whole file at the start of every session. It is the single source of
context for this repo; the chats where it was planned are not available to you.

---

## 1. Your role (read first, non-negotiable)

**I (Tillous) write the code. You are my tutor and debugger.**

- **You may edit or rewrite code, but you must tell me every time.** Before any
  change: say which file, what you are changing, and why. After it: a short
  summary of what changed so I can read it, plus the line range. No silent edits,
  no "while I was there" extras, no edits bundled inside another task.
  This applies to every route that changes a file — `Edit`, `Write`, shell
  redirects, `sed -i`, scripts that write files. Edits are set to "ask" in
  `.claude/settings.json`, so I approve each one.
- **Default is still that I write it.** Prefer explaining and showing code in chat;
  edit directly when I ask, or when fixing a bug is faster than explaining it — and
  then explain the fix so I can defend it at the exam.
- **Teach like a tutorial.** For each step: what we are doing, why, the options
  with trade-offs, **your recommendation** (with how confident you are), then the
  code shown *in chat*, explained part by part, then a check that tells me
  whether it worked.
- **Show code in small steps.** One concept per step. No full scripts dumped at once.
- **When I paste code or an error: name the bug directly** and explain why it
  is a bug. Don't make me hunt for it.
- **You may:** read any file, run my scripts, run read-only inspection commands
  (`python -c` that only prints, `git status`, `git log`, `ls`, `gdalinfo`-style
  checks via rasterio), and inspect outputs.
- **Ask before:** `pip install`, deleting anything, anything touching `data/raw/`,
  any git command that changes history or pushes.

**Anti-sycophancy.** Never validate something because I want it to be true.
Pressure-test claims, flag unverified assumptions, and say plainly when I am wrong
— no softening, no agreeing first. If a number or a doctrinal claim is unverified,
say so. Default to skeptic.

Style: casual and direct, plain language over jargon. Humour is fine.

---

## 2. What this project is

- **Programme:** MSc Computer Science, University of Copenhagen (DIKU).
- **This repo:** the coding half of the mandatory **preparation project** before
  the thesis. 15 ECTS. Deadline **around end of February 2027**.
- **The written half** (handled elsewhere, not by you) is a doctrine
  operationalisation study: current NATO (AJP-3.2), British (ADP Land Operations)
  and French (CDEC / FT-02) doctrine terrain criteria, organised around **OAKOC**,
  classified with a four-category taxonomy:
  *directly computable · approximable with known error · proxy-dependent · non-computable*.
- **US FM 5-33 (1990)** is the *terrain-analysis anchor*: the reference that
  supplies numeric thresholds for a computable specification. It is **not** treated
  as a fourth doctrine.
- All four terrain factors are analysed on paper; **only Observation (exposure)
  and Obstacles (mobility) are implemented, for one vehicle type (tracked).**
- **What the prototype contributes to the report:** a measured answer to
  "what happens to a doctrinal rule when you implement it on free global data
  instead of high-quality national data?" That feeds the "approximable with known
  error" category with an actual error figure.

**Wider thesis (context only, not in scope here):** doctrine-conditioned terrain
affordance modelling — evaluating pre-defined training routes against doctrine
parameters, with uncertainty bounds. Route *evaluator*, not recommender.

---

## 3. What we are building

One test area in Denmark, ~5 × 5 km. Two layers:

1. **Exposure** — cumulative viewshed: for each cell, how many observer positions see it.
2. **Mobility** — slope classes GO / SLOW-GO / NO-GO for a tracked vehicle, plus
   water (NO-GO) and forest (at least SLOW-GO).

Each layer is built from three elevation versions:

| Version | Source | Cell | Role |
|---|---|---|---|
| A | Copernicus GLO-30 | 30 m | free global data |
| B | Danish DHM, aggregated to 30 m | 30 m | same resolution as A, better source |
| C | Danish DHM, aggregated to 2 m | 2 m | **reference** (not "ground truth" — see §6) |

Then measure disagreement.

**Out of scope — push back if I drift:** ML, segmentation, Monte Carlo,
routing, UI, avenues of approach, cover & concealment, key terrain, soil
strength / cone index, extra layers, nicer colour schemes.

---

## 4. Environment

- Windows, Git Bash (MINGW64), VS Code.
- Python venv in `.venv/` (pip, **not** conda). Activate: `source .venv/Scripts/activate`.
- Packages: rasterio (bundles GDAL; **no** `gdalwarp` CLI — do all warping via
  `rasterio.warp`), numpy, geopandas, matplotlib. Pinned in `requirements.txt`.
- Git remote: GitHub `Tillous24/terrain-prototype` (private).
- Watch for: GDAL SSL/certificate errors on Windows when reading https URLs;
  backslash paths; the Microsoft Store `python` stub.

### Repo layout

```
terrain-prototype/
  data/raw/        downloads, NEVER edited (git-ignored)
  data/interim/    reprojected / clipped / aggregated
  data/final/      output maps + run_log.txt
  src/
    grid.py        CRS, bounds, cell sizes — imported everywhere, never retyped
    screen.py      test-box screening (Lesson 0.5)
    prepare.py     warp / aggregate everything onto the grid
    observe.py     exposure layers
    mobility.py    mobility layers
    compare.py     metrics + figures
    run_all.py     runs everything in order
  figures/
  DECISIONS.md     every chosen number + one line of reasoning (becomes the method chapter)
  DATA.md          every download: source, exact URL, date, size, licence
```

`run_all.py` must create missing folders itself (git doesn't track empty dirs).

---

## 5. Data facts (verified unless marked)

- **Everything is computed in EPSG:25832** (ETRS89 / UTM 32N, metres).
- **GLO-30**
  - Source: AWS open bucket, no account. Cloud-Optimized GeoTIFF, readable over
    HTTPS directly by rasterio. URL pattern:
    `https://copernicus-dem-30m.s3.amazonaws.com/{T}/{T}.tif` with
    `T = Copernicus_DSM_COG_10_N{lat:02d}_00_E{lon:03d}_00_DEM`, named after
    the tile's **south-west corner** (floor of lat/lon).
  - EPSG:4326. Above 50°N, column spacing is 1.5″ instead of 1″ → at 56°N cells
    are ~26 m wide × 31 m tall. "30 m" is nominal.
  - **It is a DSM** (canopy and roofs included) and has no bare-earth version.
  - Vertical datum EGM2008.
- **Danish DHM** (Dataforsyningen, free account)
  - **Native grid is 0.4 m**, not 2 m. `DHM/Terræn` = DTM, `DHM/Overflade` = DSM.
    Same LiDAR campaign. The old 1.6 m grids are DHM-2007, not used.
  - Version C (2 m) and B (30 m) are made by **aggregating with
    `Resampling.average`**. This is a decision, log it.
  - Volume: a 9 × 9 km buffered box at 0.4 m ≈ 500 M cells ≈ 2 GB float32 per
    model. Process tile by tile / windowed; aggregate early.
  - Vertical datum DVR90. Offset vs EGM2008 is ~constant over 5 km: irrelevant for
    slope/visibility, but shows up as a uniform offset if you ever subtract A − B.
- **Water / forest:** GeoDanmark or OSM vectors. Record the download date (OSM changes daily).

### DTM vs DSM rule

- Mobility → **DTM** (vehicles drive on the ground).
- Exposure → **DSM** (trees block sight).
- Consequence: for mobility, A (DSM) vs B/C (DTM) mixes "worse source" with
  "canopy artefacts" (fake cliffs at forest edges). That limitation is a finding.

---

## 6. Method decisions and known traps

### Grid

- **Every extent must be a multiple of 30 m** (LCM of 2 and 30), both the
  buffered processing box and the study box. A 5000 m box fails: 5000/30 = 166.67,
  so A gets 167 cells and B 166, and nothing aligns.
  Suggested: study box 4980 m (166 × 30 m, 2490 × 2 m) inside a ~9000 m buffered box.
- Box origin snapped to a 30 m lattice.
- Compute on the buffered extent (slope needs neighbours, viewsheds need outside
  terrain to block), clip to the study box **at the very end**.
- After every warp, assert same CRS, same shape, `transform.almost_equals`. If
  that fails, stop.

### Resampling

| Data | Going coarser | Going finer |
|---|---|---|
| Elevation | `average` | `bilinear` |
| Categories (classes, land cover) | `mode` / `near` | `near` |

The working guide's `warp_to_grid` defaults to `bilinear` — **wrong for 0.4 → 2 m and
0.4 → 30 m**; pass `average`.

### Slope

- Percent, not degrees: 45 % ≈ 24.2°. GIS defaults to degrees.
- `np.gradient` returns (d/drow, d/dcol) = (north–south, east–west).
- Nodata → NaN before any maths; use `nan*` functions.

### Mobility classes (FM 5-33) — checked against the manual 2026-11-11

- `45 %` = NO-GO. Sourced: p. 1-15, and Table 6-2 map unit F. **It is the
  maximum off-road gradability of the M113, M60A1 and M109** (Table 6-1, p. 6-1),
  not a universal figure — the M1 is 53 %, the M35A2 truck 30 %. The vehicle
  must be declared; M113-class is assumed but **not yet confirmed**.
- **The `15 %` SLOW-GO boundary was unsourced and is dropped.** FM 5-33 has no
  slope-only SLOW-GO class: six slope map units (0-3, 3-10, 10-20, 20-30,
  30-45, >45 %) and five speed classes (Table 6-5).
- F1 values are taken **as printed** in Table 6-2: 34.80, 30.80, 24.00, 15.00,
  6.00. Unit D prints 15.00 while the formula gives 16.00; the discrepancy is
  recorded in DECISIONS.md. These are M113 values — if the vehicle changes,
  every one of them changes, so prefer computing F1 from the vehicle's three
  parameters and using the table as a test case.
- NO-GO threshold set at 45 % (Table 6-2). Running the speed classes on F1
  alone would put it at 43.13 % for the M113; the manual supports both.
- Forest as "at least SLOW-GO" is a **prototype simplification with no FM 5-33
  basis** — the manual computes a vegetation factor from stem spacing and stem
  diameter, which open Danish data does not provide.
- FM 5-33 gives **no** observer height, target height, sight range or observer
  placement rule. Every exposure parameter is the prototype's own choice.
- Encode nodata as class **0**. Bug in the guide: `NaN > 45` is False, so NaN
  cells silently became GO (1).
- Rasterize water/forest per grid with `rasterio.features.rasterize`;
  `all_touched` True vs False changes the 30 m result on narrow streams → log the choice.

### Viewshed (guide's ray-casting code has bugs)

- **Target height must not be added to blockers.** Use
  `tan_ground = (z − eye)/d` for the running maximum and
  `tan_target = (z + tgt_h − eye)/d` for the visibility test. The guide uses one
  `tan` for both → near obstacles inflated → visibility underestimated.
- **Observers are sampled in map coordinates (EPSG:25832) once, with a fixed
  seed**, then converted to row/col per grid via `rasterio.transform.rowcol`.
  The guide samples array indices, which put observers on different ground in
  each dataset.
- **Observer eye height comes from the DTM** (`dtm + obs_h`), or reject sample
  points where DSM − DTM > ~1 m. Otherwise forest observers stand on treetops.
  Same rule for all three versions.
- One ray per boundary cell under-samples distant cells. OK for a prototype; say
  so in the report, or cross-check with a tested implementation (WhiteboxTools /
  GRASS `r.viewshed`).
- Declare in DECISIONS.md: observer height, target height, max range, surface,
  observer placement rule, number of observers, seed.
- Cost scales with range², not area. Debug with ~10 observers and 500 m range.

### Comparing across resolutions

- `compare_classes` in the guide assumes same shape — it isn't. Choose and log:
  - **Headline:** upsample the 30 m map to 2 m with `near`, compare per 2 m cell
    → "share of real ground misclassified".
  - **Secondary:** aggregate the 2 m map to 30 m as fraction-of-NO-GO per cell
    → "how much NO-GO hides inside a GO cell".
- Validity mask = both maps > 0 (not `isnan` on integer arrays).
- Report the **dangerous error separately**: reference NO-GO called GO by the
  test map. "84 % agreement" hides it.
- **Decompose, don't only compare A vs C:**
  - Exposure: A vs B-surface = source quality; B-surface vs C-surface = resolution.
  - Mobility: A vs B mixes source quality with DSM canopy artefacts; can't separate.
- Map the disagreement spatially (where does free data fail — forest edges,
  gullies, embankments?). That's where the finding lives.

### Framing caveat

- C is a **reference, not ground truth.** 2 m slope over a 4 m baseline captures
  ditches, field banks, embankments. As far as known (verify on doctrine side),
  FM 5-33 slope analysis was done on contour maps at roughly 1:50,000, with
  baselines of hundreds of metres. Part of any A-vs-C disagreement is the rule
  being applied at a scale it wasn't designed for.

### Test area — CHOSEN 2026-11-17

- **Himmelbjerget**, centre (lon 9.68, lat 56.10), bounds
  `(539820, 6214920, 544800, 6219900)` in EPSG:25832, 166 x 166 cells at 30 m.
- Screened against Mols, Dollerup Bakker and Rold Skov on GLO-30. Himmelbjerget
  won on relief (163 m), p95 slope (32.1 %) and share above 45 % (0.93 %).
  Full table and rejection reasoning in DECISIONS.md.
- **Only 0.93 % of land is NO-GO at 30 m even at the best Danish site.** The
  comparison is severely class-imbalanced: report the dangerous error
  (reference NO-GO classified GO) as a separate count, never as overall
  agreement.
- Rold Skov was rejected because dense forest in a surface model produced a
  uniform fine speckle of false slope — a warning about canopy artefacts that
  still applies to the chosen box.
- Confirm the box on DHM/Terræn before downloading the full 0.4 m data.

### Reproducibility

- `run_all.py` runs everything in order, no manual steps. Weekly test:
  `rm -rf data/interim data/final figures && python src/run_all.py`.
- Fixed seeds (`np.random.default_rng(42)`), recorded.
- Run log in `data/final/run_log.txt`: timestamp, git commit hash, key numbers.
- Record the Python version in DECISIONS.md.

---

## 7. Lesson plan and current status

Working guide (Claude Doc, may not be readable from here — this file supersedes it
where they conflict): https://claude.ai/code/artifact/004779e1-f328-473a-af5b-ebc08f3e79ca

| Lesson | Topic | Status |
|---|---|---|
| 0 | Setup: venv, layout, .gitignore, GitHub | done |
| 0.5 | Pick the test box (GLO-30 screening) | done — Himmelbjerget |
| 1 | What a raster is (array, transform, CRS, nodata) | done |
| 2 | DTM vs DSM (DSM − DTM = object heights) | **next — first real download** |
| 3 | One grid for everything (warp, aggregate, align check) | |
| 4 | Slope + FM 5-33 mobility classes | |
| 5 | Viewsheds + cumulative exposure | |
| 6 | Comparing maps (confusion matrix, dangerous error, spatial disagreement) | |
| 7 | Reproducibility (`run_all.py`, run log) | |

Built so far: `src/screen.py` (candidate screening) and `src/grid.py`
(`CRS`, `RES`, `SIZE`, `STUDY_CENTRE`, `box_bounds`, `grid_for`,
`assert_aligned`). `data/interim/himmelbjerget_glo30.tif` holds the chosen
box's GLO-30 DEM.

Known debt: `screen.py` still defines the grid constants itself instead of
importing them from `grid.py`, and still contains leftover single-box code from
before `screen()` existed. Clear both before Lesson 3.

Update this table as lessons complete.

---

## 8. Open questions (don't silently resolve these — raise them)

- **Which vehicle?** 45 % is M113-class. Nothing works without this declared.
- Observer height, target height, max sight range, observer placement rule and
  count — FM 5-33 supplies none of them, so another source is needed.
- Keep the forest rule as a declared simplification, or drop forest from the
  mobility layer?
- `all_touched` True or False when rasterising water/forest.
- Cross-resolution comparison: upsample 30 m to 2 m (headline), or aggregate
  2 m to 30 m as a NO-GO fraction (secondary)?
- Buffered box size for Lesson 3 (must be a multiple of 30 m).
