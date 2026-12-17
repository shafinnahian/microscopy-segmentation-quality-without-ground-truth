# History

## From the single-file version

This repository restructures the earlier single-file version by Debora
(`unlabeled.py`, `find_proofread.py`, `unlabeled_qc.py`). Every function was moved
without changes; only imports and folder paths differ. Checked: on the training
tables the scores match the old version to the last decimal, and shape cues,
simulated damage and settings are identical; the vesicle and placenta rankings
were identical to hers.

| Old `unlabeled.py` section | New place |
|---|---|
| Finding and reading files | `files.py`, `preprocessing/masks.py` |
| Shape cues | `features.py` |
| Placement check | `preprocessing/images.py`, `placement.py` |
| Learning and scoring | `model.py` |
| Evaluation, training data | `metrics.py`, `simulate.py`, `pipeline.py` |
| `main()` | `cli.py` (+ `main.py`) |
| `find_proofread.py`, `unlabeled_qc.py` | `lamellae/` |

Defaults changed: the input folder is `data/raw` (was the script's own folder)
and the output folder is `results/` (was `FOLDER/unlabeled_ranking`).

## Changes since (16-17 Dec 2026)

- **Safety:** a candidate file that vanishes during a run stops it, and no
  ranking is written; a file that exists but cannot be read is ranked last with
  a warning. Old ranking files are deleted at the start of each run.
- **Cache** (`data/cache`) and **GPU** support (CuPy, automatic CPU fallback).
- **Lamellae:** the trained model is saved to `models/`, where `rank` finds it
  on images without `key.csv`; measurements moved to `data/cache`. Ranked review
  list `review_list_lamellae.csv` added.
- **Plan steps added:** input checks, `look`, object F1, PCA cross-check,
  `validate`, `check`, ranking file for the lamellae, 3D quality alarm (tested,
  failed, so not used).
- **Lamella numbers:** an earlier run on a compressed copy of the images gave
  155/169 correct, 14 odd-patch warnings and an alarm that found 29 of 33 poor
  labels; on the original images the same code gives 156/169, 10 and 25 of 33.
- **Placenta training** (17 Dec): copies with two or three damage kinds combined
  were added (plan problem 7). Kept because, by a rule fixed beforehand, the
  mean and nested Spearman stayed at 0.88 and 0.87 while the worst
  left-out-damage result rose from 0.06 to 0.57. `train --only placenta` now
  leaves the vesicle table untouched.
- **Spatial maps and review strategy** (17 Dec): `python main.py maps` marks
  likely errors in each top pick from its own shape (lamellae: borders without an
  image edge), tests the maps on the ground truth and writes
  `results/review_priority.csv` (3 tiers over all datasets). Regions are ranked by
  the number of flagged voxels: ranking by share was tested first and was worse
  than random.
- **Iteration 7** (17 Dec, branch `asif/iteration-7`): no change to the model or
  the rankings.
  - Input check: the team's preprocessing code (`segqa`) lists the same 376
    vesicle and 676 lamella candidates, with identical file contents.
  - Edge contrast (from `segqa`) tested for the placenta before any training:
    Spearman with true Dice +0.16 (WL011) and -0.38 (WL019). Rule fixed
    beforehand: keep only if no volume gets worse; with opposite directions it
    could not pass, so it was dropped.
  - `validate` now also reports a shuffled-answer test and a chance check
    (p-value per volume and for the mean) for the 3D data.
  - Method document corrected after a literature check: damaged copies shape half
    of the vesicle score; the volume is the unit of evidence; the nested estimate
    is optimistic because only tree settings are chosen inside the loop; alarm
    limits and Dice-lost figures labelled.
