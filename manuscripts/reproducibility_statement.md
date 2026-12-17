# Reproducibility statement (draft)

* Code: `src/ecoresolve` (unit-tested; `python -m pytest`), pipelines in `scripts/`, parameters in `configs/`.
* Data: public sources only so far — CHIRPS v3.0 (CHC/UCSB), Landsat Collection 2 Level-2 (USGS),
  HLS v2, Sentinel-1/2 (Copernicus), ESA WorldCover (CC-BY-4.0), geoBoundaries (ODbL-1.0), all accessed via
  HTTP or the Microsoft Planetary Computer STAC API. Raw data are not redistributed; scripts regenerate them.
* Provenance: each derived artefact has a JSON manifest (sources, access date, parameters, output
  SHA-256, package versions) in `reports/**/*_manifest.json`.
* Randomness: seeds are passed explicitly (`spatial_block_folds(seed=...)`).
* Environment: Python 3.13.0, Windows 11; versions per manifest. Docker image planned.
* Literature: queries frozen in `configs/literature_queries.json`; corpus in
  `literature/search_results/corpus.jsonl`.
