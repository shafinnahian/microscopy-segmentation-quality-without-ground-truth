# Unlabeled: segmentation quality without ground truth

Machine Learning for Microscopy Hackathon, challenge 1.8 (Rosalind Franklin Institute).

Unlabeled takes several candidate segmentations of the same image or volume (ROI)
and ranks them from best to worst **without seeing the correct answer**. One
program covers all three challenge datasets. Each candidate is judged on its own
shape: candidates are never overlaid, merged or voted on (the organisers ruled
that out).

| Dataset | Imaging | ROIs | Candidates per ROI |
|---|---|---|---|
| Vesicles | 3D cryo-electron tomography | 47 | 8 |
| Placenta | 3D synchrotron X-ray CT | 20 | up to 10 |
| Lamellae | 2D cryo-FIB SEM | 169 | 4 |

## Results

Every number comes from volumes or images the model never saw in training
(leave one out). Spearman: 1 = perfect order, 0 = random order.

| Dataset | Measure | Result | Baseline |
|---|---|---|---|
| Vesicles (5 volumes with ground truth) | Spearman with true Dice | **0.90** (nested about 0.87-0.89) | volume alone 0.15 |
| Placenta (2 volumes with ground truth) | Spearman with true Dice | **0.88** (nested 0.87) | volume alone 0.74 |
| Lamellae (169 images, 61 lamellae) | Proofread label found | **92.3%** (95% CI 84-98%) | guessing 25%; shuffled answers 23.9% |

The 3D scores are **relative**: they order candidates within a ROI but cannot
say on their own whether a candidate is good (a 3D quality alarm was built and
failed its test). Method, all tests and limitations:
[docs/METHOD_AND_RESULTS.md](docs/METHOD_AND_RESULTS.md); figures in [docs/figures/](docs/figures/).

**What the challenge asks for, and where it is:**

| Expected output | Where |
|---|---|
| Ranking of all predictions for each tomogram/image | `results/*/ranking_*_all.csv` (3 CSVs, uploaded separately) |
| Quality assessment without ground truth | `results/*/scores_*.csv`, lamellae probabilities and estimated Dice |
| Spatial maps of potentially incorrect regions | `python main.py maps` -> `results/maps/` (tested on the ground truth: flagged spots are wrong 1.6x / 6.3x / 2.6x as often, vesicles / placenta / lamellae) |
| Strategy for prioritising expert review | `results/review_priority.csv` (3 tiers over all datasets) and [the strategy](docs/METHOD_AND_RESULTS.md#review-strategy) |

## Literature research with Valency (Bond)

We connected the Valency MCP (Bond) to Claude and used it from the first idea to
the final write-up. It found the papers that shaped the method, and it led us to
the test that exposed the placenta model's weakness to unseen damage types.
Reading every cited paper in full through Valency also showed that four of our
claims went further than their sources, so we corrected them. How we used it,
with concrete examples: [docs/VALENCY.md](docs/VALENCY.md). Teammates adding
their own part follow [docs/guideline.md](docs/guideline.md).

## Quick start

```bash
pip install -r requirements.txt          # Python 3.14; versions of the frozen run
# download the 3 datasets from Zenodo (vesicles 24830753, placenta 24831145,
# lamellae 24786597), unzip them into data/raw/ exactly as shown in data/raw/README.txt
python main.py rank                      # rank everything -> results/
python main.py check                     # re-read every ranking CSV: must print PASS
```

| Command | What it does |
|---|---|
| `python main.py rank` | rank every dataset found in `data/raw` |
| `python main.py evaluate` | true Dice and object F1 of the volumes with ground truth |
| `python main.py validate` | all validation tests (run `evaluate` first) -> `results/validation/` |
| `python main.py look` | middle slices with candidate outlines -> `results/look/` |
| `python main.py maps` | spatial maps of likely errors + review priority list (run after `rank`) -> `results/maps/`, `results/review_priority.csv` |
| `python main.py check` | final check of every ranking CSV before hand-in |
| `python main.py train` | rebuild `data/training/*.csv` (about 25 min) |

Options: `--only vesicles|placenta|lamellae`, `-o OUTPUT_FOLDER`, `-j JOBS`,
`--device auto|cpu|cuda`. On Windows, use `py -3 main.py ...` if `python` is not found.

**Submission files** (one column `file`, best candidate first within each ROI):
`rank` writes them to `results/vesicles/ranking_CryoET_all.csv`,
`results/placenta/ranking_WL_all.csv` and `results/lamellae/ranking_lamellae_all.csv`. Every results folder has a
`README.txt` that explains its files and lists warnings from that run.

## How it works

1. Read and standardise every candidate mask (`preprocessing/`).
2. Measure its shape defects as shares of its own size: roughness, tiny
   fragments, thick blobs, gaps, flat cut faces, closed rings (vesicles), plus
   its labelled volume (`features.py`).
3. Express each measure relative to the other candidates of the same ROI
   (z-scores, `model.py`).
4. An extra-trees forest, trained on real and deliberately damaged examples,
   turns the measures into one score (`model.py`, `simulate.py`).
5. Sort each ROI best-first and write the CSVs (`pipeline.py`).

Lamellae work differently: about 170 measures per label, including how well the
borders follow the image, and a logistic regression that finds the proofread
label. A second model estimates each label's Dice and writes a ranked review
list for an expert (`lamellae/`).

## Repository layout

```
main.py                  entry point
requirements.txt         pinned packages
src/unlabeled/
  cli.py                 command-line options
  config.py              all settings and folder paths
  files.py               finds the datasets, groups candidates by ROI, checks sizes
  preprocessing/         masks.py (read a mask), images.py (prepare tomograms)
  features.py            shape measures of one candidate
  simulate.py            damaged copies of the ground truth for training
  model.py               scores (extra-trees), PCA cross-check, 3D alarm
  placement.py           vesicles: warns if a mask is not on the dark membranes
  metrics.py             Dice, object F1, Spearman
  pipeline.py            rank, evaluate, train
  validation.py          'validate' for the 3D data
  validation_lamellae.py 'validate' for the lamellae
  look.py, check.py      'look' and 'check'
  maps.py                'maps': spatial maps of likely errors, their test, review priority
  readmes.py             the README.txt written into each results folder
  cache.py, device.py    measurement cache; CPU/GPU choice
  lamellae/              find_proofread.py, unlabeled_qc.py (2D part)
data/
  raw/                   challenge datasets (not in git)
  training/              training tables the 3D models learn from
  cache/                 saved measurements (not in git; rebuilt when needed)
models/                  trained lamella model (made by 'rank' when key.csv exists)
results/                 output of the commands (not in git)
tests/                   python tests/test_smoke.py ; python tests/test_commands.py
docs/                    METHOD_AND_RESULTS.md, HISTORY.md, figures/ (make_figures.py),
                         VALENCY.md (how we used Valency), guideline.md (adding to it)
```

## Pipeline steps -> code

The method in 13 steps, and where each one lives in the code.

| # | Step | Code | Status |
|---|---|---|---|
| 1 | Group the files | `files.find_volumes` | done |
| 2 | Standardise the masks | `preprocessing/masks.py`, `files.check_volumes` | done; wrong size reported, broken mask ranked last |
| 3 | Look before measuring | `look.py` | done |
| 4 | True quality where known | `metrics.dice`, `metrics.object_f1` | done (`evaluate`) |
| 5 | Shape of each candidate | `features.shape_cues`, `ring_cues` | done |
| 6 | Measure for missing objects | `volume` cue; `simulate.copies_without_vesicles` | done; score falls at 10/30/50% deleted |
| 7 | Compare within the ROI | `model.model_input` | done; masks never overlaid |
| 8 | Training examples | `simulate.py`, `pipeline.train` | done; placenta damage also combined |
| 9 | Learn the weights | `model.fit_and_score`; `lamellae/find_proofread.py` | done |
| 10 | Label-free cross-check (PCA) | `model.fit_pca`, `model.pca_score` | done; README names disagreeing ROIs |
| 11 | Validate, then freeze | `validation.py`, `validation_lamellae.py` | done (`results/validation/`) |
| 12 | Rank and write the CSV | `pipeline.rank_3d`, `rank_2d`; `check.py` | done; `check` PASS |
| 13 | Quality alarm | `lamellae/unlabeled_qc.py` (2D); `model.fit_alarm` (3D) | 2D done; 3D tested and failed, so 3D scores are relative |

## Cache

Measuring the masks is the slow part, so results are saved in `data/cache` and
reused. A measurement is redone only when the code that reads or measures masks
changes (`preprocessing/`, `features.py`, `placement.py`), a setting it depends
on changes, the input file changes (size or modification time), or the cache is
deleted. Changing only the model retrains in seconds. To force a full
recompute, delete `data/cache`. CPU and GPU give the same numbers.

## GPU (optional)

The slow 3D filters can run on an NVIDIA GPU with CuPy:

```bash
pip install cupy-cuda13x     # CUDA 13 (cupy-cuda12x for CUDA 12; must match the toolkit)
export CUDA_PATH='C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v13.2'   # if CuPy cannot find it
```

`--device auto` (default) uses the GPU when available, else the CPU; the first
line printed says which. A file that does not fit in GPU memory is redone on
the CPU; results are the same either way. With a GPU, `-j 1` or `-j 2` is best.
Training and the lamellae part always run on the CPU.
