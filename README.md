# Microscopy segmentation quality without ground truth

Our entry for hackathon challenge 1.8, *Segmentation Quality Assessment Without Ground Truth* (Rosalind Franklin Institute). Deadline: 17 December 2026.

**Status:** data preprocessing is done for the vesicles and lamellae. No ranking code or results are in this repo yet.

## The challenge

Automated segmentation of 3D microscopy data is easy to run but hard to check: judging quality still needs expert annotations. The task is to assess segmentation quality and find likely errors without ground-truth labels.

Expected outputs:

- an automated quality assessment that needs no ground truth;
- a ranking of all predictions for each image or volume;
- quality metrics and/or spatial maps that point to likely errors;
- a strategy for deciding what an expert should review first.

## Datasets

| | Vesicles | Placenta | Lamellae |
|---|---|---|---|
| Imaging | Cryo-electron tomography, 3D | Synchrotron X-ray CT, 3D | Cryo-FIB SEM, 2D |
| Images or volumes | 47 | 20 | 169 (plus 169 held back) |
| Candidates per image | 8 | up to 10 | 4 |
| Ground truth available | 5 | 2 | `key.csv` for all 169 |
| Source | [Zenodo 24830753](https://zenodo.org/records/24830753) | [Zenodo 24831145](https://zenodo.org/records/24831145) | [Zenodo 24786597](https://zenodo.org/records/24786597) |

The data is not stored in this repo. Download it from Zenodo.

## Ground rules from the organisers

- **No voting or consensus.** The 3D candidates are degraded copies of the ground truth, so combining them would nearly rebuild it. Candidates may be compared only through summary numbers, never by overlaying or merging masks.
- **The deliverable is a ranking within each image or volume**, best first, in a CSV with one column named `file`. It is not a ranking across images.
- **90% of the 3D ground truth is held out for judging**, so our own test results will be optimistic.
- **The metric should work in 2D and 3D.** A 2D measure applied slice by slice is acceptable.
- For the lamellae, the source dataset (Zenodo record 21804785) must not be used to identify the proofread labels.

## Our approach

We rank the candidates of every image by judging each one on its own shape. One program covers all three datasets. The full plan, with the literature behind each decision, is in [`docs/process-steps.pdf`](docs/process-steps.pdf).

The method rests on five ideas:

1. Describe each candidate by its shape, with every measure taken as a share of the candidate's own size.
2. Compare candidates only through these numbers.
3. Learn how to weigh the measures from the few ground truths, plus deliberately damaged copies where ground truth is scarce.
4. Add one measure that sees missing objects, which share-based measures cannot.
5. Test only on images never used for training, freeze the method before the final test, and report a risk-coverage curve.

### Process steps

1. **Group the files.** Attach each prediction to its image and any ground truth.
2. **Standardise the masks.** Vesicles and placenta become binary; lamellae keep classes 0 to 4. Size mismatches are reported, never silently fixed.
3. **Look before measuring.** View a few images with each candidate's outline.
4. **Measure true quality where it is known.** Dice against ground truth, plus per-object F1 for the vesicles, computed per image before averaging.
5. **Describe each candidate by its shape alone.** Roughness, tiny fragments, thick blobs, gaps, flat cut faces, and for vesicles the share of the label forming closed rings in each slice.
6. **Add the measure that sees missing objects.** Labelled volume compared with the other candidates of the same image.
7. **Compare within each image through numbers only.** Every measure becomes a z-score within its image.
8. **Build training examples.** Real candidates of the ground-truth images, plus damaged copies of the ground truth with known Dice.
9. **Learn how to weigh the measures.** An extra-trees forest for the 3D data; a logistic regression for the lamellae, which learns which label looks proofread.
10. **Cross-check with a score that needs no ground truth.** A principal-component score over the same measures.
11. **Validate, then freeze.** Leave one image out, leave one damage type out, leave one lamella model out, and a shuffled-answer test. Nothing changes after this point.
12. **Rank and write the CSV.** One `file` column, best first within each image.
13. **Flag what a ranking cannot say.** A quality alarm estimates each candidate's quality on its own and sends low ones to an expert as a ranked review list.

### What changes per dataset

- **Vesicles.** Ring-based measures within slices, because the missing wedge removes the tops and bottoms of vesicles. Trained on the 40 real candidates of the 5 ground-truth volumes plus copies with vesicles deleted. An image-contrast placement check warns but never changes the ranking.
- **Placenta.** Two ground truths are too few to learn from, so the model learns mostly from simulated volumes and predicts position within the image, not Dice itself.
- **Lamellae.** The task is to find which of the four labels a person proofread. Images of the same lamella stay together in training or testing.

## What we hand in

- a ranking CSV per dataset;
- this code;
- a short video;
- a Google document describing the method.

## Preprocessing

Needs [uv](https://docs.astral.sh/uv/). Put the downloaded data under `data/raw/` (ignored by git):

```
data/raw/vesicles/   image/  segmentations/  sample_groundtruth/
data/raw/lamellae/   data/  labels.csv  key.csv
```

Then run, once per dataset:

```
uv sync
uv run segqa vesicles --raw data/raw/vesicles --processed data/processed/vesicles --manifests manifests --truth data/truth
uv run segqa lamellae --raw data/raw/lamellae --processed data/processed/lamellae --manifests manifests --truth data/truth
```

Both together take about 15 seconds and 5 GB of disk. Rerunning rewrites everything from the raw data. Leave out `--truth` for data that has no answers, such as the held-back lamella set.

What it writes:

| Output | Content |
|---|---|
| `data/processed/<dataset>/<roi>/image.npy` | The image as float32, with its 1st and 99th percentiles mapped to 0 and 1. Not clipped. |
| `data/processed/<dataset>/<roi>/<candidate>.tif` | Each candidate mask, unchanged, under a neutral name. |
| `manifests/<dataset>.csv` | One row per candidate: image, source file, shape, pixel size, whether it is usable, content hash. |
| `manifests/<dataset>_issues.csv` | Every error and warning found. Empty for the current data. |
| `data/truth/<dataset>.csv` | Vesicles: Dice and object F1 for the 5 volumes with ground truth. Lamellae: which label is proofread, and each label's Dice against it. |

Rules the preprocessing follows:

- **Read the manifest, not the folders.** It is the list of candidates. A candidate that fails a check stays in the manifest with `valid` set to false, so it can be ranked last rather than lost.
- **Candidate masks are never cleaned or changed.** Their defects are what we measure.
- **Candidate names carry no hint.** The slot letter or prediction number appears only in the `source` column and must never be used as a feature.
- **Answers live only in `data/truth/`,** which git ignores. The manifests never say which candidate is right.
- **Lamella `batch_01` (25 images) is the locked test set.** Its rows have `split` set to `locked_test`. Do not train or tune on it.
- **Pixel size is recorded, not corrected.** Lamella images come at five pixel sizes from 19.5 to 54 nm; the vesicles are 1.584 nm.

What each output column means, and the rules for code built on top, are in [`docs/preprocessing.md`](docs/preprocessing.md).

Before a commit: `uv run ruff check .`, `uv run ruff format --check .` and `uv run pytest`.

## Repository layout

```
README.md
CONTRIBUTING.md           how to branch, commit and open a pull request
docs/process-steps.pdf    full plan and methodology, with sources
docs/preprocessing.md     what preprocessing produces and how to use it
src/segqa/                preprocessing code
tests/                    tests on synthetic data
manifests/                one row per candidate, and the issues found
data/                     raw, processed and truth data (not in git)
```
