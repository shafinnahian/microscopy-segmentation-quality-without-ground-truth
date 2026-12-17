# Preprocessing: what it gives you and how to use it

Read this before you write feature, training or ranking code. How to run the preprocessing is in the [README](../README.md#preprocessing); this page explains what it produces and why.

Preprocessing ranks nothing. It covers steps 1, 2 and 4 of [the plan](process-steps.pdf): group the files, check the masks, and measure true quality where an answer exists. Every later step reads its two outputs, and reads the data itself from the raw files through the manifest. Nothing is copied or changed.

It covers the vesicles and the lamellae. The placenta data is not handled yet.

## The two outputs

| Output | Where | In git |
|---|---|---|
| Manifest: one row per candidate | `manifests/<dataset>.csv` | yes |
| Truth table: the answers | `data/truth/<dataset>.csv` | no, never |

An "ROI" is one image or volume: a tomogram for the vesicles, an SEM image for the lamellae. A "candidate" is one segmentation of it.

### Manifest columns

| Column | Meaning | What you use it for |
|---|---|---|
| `roi` | Image or volume name | Group by it for z-scores and for the final ranking, which is always within one ROI. |
| `candidate` | Neutral ID such as `c5aef67c811` | Naming the candidate in your tables and joining to the truth table. |
| `group` | Lamellae: the lamella (`batch_01` to `batch_07`). Vesicles: same as `roi`. | Cross-validation folds. Images of one lamella must stay in the same fold. |
| `split` | `dev` or `locked_test` | Leave `locked_test` rows out of all training and tuning. |
| `image`, `source` | Paths of the image and the candidate, relative to the raw folder | Opening the files, and the original file name for the submission CSV. Never a feature. |
| `image_ok` | Whether the image passed its checks | Skip image-based measures when false. |
| `shape` | Image shape, such as `25x512x512` | Information only. |
| `image_dtype` | How the image is stored: `float32`, `uint8` or `uint16` | Lamellae: the 28 `uint16` images are a separate acquisition group (see below). Report results for them separately. |
| `pixel_size_nm` | Size of one pixel or voxel | Converting pixel measures to nanometres. |
| `valid` | Whether the candidate passed its checks | Rank invalid candidates last. Do not drop them. |
| `hash` | Hash of the mask content | Checking your data matches everyone else's. |

`manifests/<dataset>_issues.csv` lists every error and warning. It is empty for the current data.

### The data itself

There are no processed copies. Read each image and mask from the raw folder:

- Pass every mask whose `valid` is true through `segqa.validate.standardise(mask, n_labels)`, with `n_labels` 2 for vesicles and 5 for lamellae. This is step 2 of the plan: for vesicles everything above 0 becomes 1; lamellae keep classes 0 to 4. The `valid` flag, the `hash` and the truth scores all describe the standardised mask. Nothing else about a mask is ever changed.
- Images are not normalised. Vesicle volumes are float32; lamella images are 8-bit or 16-bit, so convert to float before any arithmetic. Write image measures relative to the image's own spread, as `segqa.edge.edge_contrast` does.
- The 16-bit lamella images differ from the 8-bit ones in contrast, not only in scale. After mapping the 1st and 99th percentiles to 0 and 1, their median still sits at 0.35 against 0.53, in every lamella. They were also taken at other pixel sizes (27 and 54 nm against 26 nm). No brightness rescaling makes the two groups comparable, so treat `image_dtype` as a group to test on, not something to correct.

### Truth tables

| Dataset | Columns | Rows |
|---|---|---|
| Vesicles | `roi`, `candidate`, `dice`, `object_f1` | 40: the 8 candidates of each of the 5 volumes with ground truth |
| Lamellae | `roi`, `candidate`, `origin`, `dice` | 676: `origin` is `proofread` or `model_1` to `model_3`; `dice` is against the proofread label |

`object_f1` matches a predicted object to a true one when their intersection over union exceeds 0.5, the "overlap > 0.5" matching of Maier-Hein et al. 2024. It counts every connected object, and the vesicle ground truth contains debris: 26–47% of its objects are under 30 voxels. The score therefore depends on how specks are treated, and no size limit is built in, because object sizes run continuously from 1 to about 10,000 voxels with no gap to place one in. Use `dice` as the main target and report `object_f1` beside it. When both masks are empty, `object_f1` is 1 (as Maier-Hein et al. recommend) and `dice` is empty; no ground truth in the current data is empty.

## Loading it

```python
from pathlib import Path

import pandas as pd
import tifffile

from segqa.validate import standardise

raw = Path("data/raw/vesicles")
manifest = pd.read_csv("manifests/vesicles.csv")
truth = pd.read_csv("data/truth/vesicles.csv")

for roi, rows in manifest[manifest.valid & manifest.image_ok].groupby("roi"):
    image = tifffile.imread(raw / rows.image.iloc[0])
    for row in rows.itertuples():
        mask = standardise(tifffile.imread(raw / row.source), n_labels=2)
        ...  # measure the mask

labelled = manifest.merge(truth, on=["roi", "candidate"])  # training rows only
```

## How it supports each step of the plan

| Plan step | What preprocessing already did |
|---|---|
| 1. Group the files | Every candidate is tied to its image in the manifest. No file-name parsing is needed. |
| 2. Standardise the masks | Shape and label values are checked, and `standardise` applies the plan's label rule. Problems are reported in the issues file and the `valid` column, never fixed silently. |
| 4. Measure true quality | Dice and object F1 are computed once, in the truth tables. |
| 5–6. Shape measures | The masks are untouched, so roughness, fragments and gaps are exactly as delivered. |
| 7. Z-score within each image | `roi` is the grouping key. |
| 8–9. Training | Join the truth table on `roi` and `candidate`. |
| 11. Validate, then freeze | `group` gives leak-free folds; `split` holds back one lamella (25 images) for a single final test. |
| 12. Write the CSV | `source` maps each candidate back to its original file. |

## Rules for code built on top

1. **Read the data through the manifest.** It is the list of candidates. Do not walk the raw folders or parse file names.
2. **Never use `source`, the slot letter or the prediction number as a feature.** In this data the proofread label sits in slot A more often than chance, and the vesicle prediction number correlates with Dice. A model would learn that shortcut and fail on the judged data.
3. **Never use `hash` as a feature.**
4. **Never clean a candidate mask** before measuring it: no hole filling, smoothing or removal of small objects. The defects are the signal.
5. **Truth stays in `data/truth/`.** Do not copy `origin`, `dice` or `object_f1` into a manifest, a committed file or a notebook output that gets committed.
6. **Do not touch `locked_test` rows** until the method is frozen.
7. **Keep every candidate in the output.** An invalid one is ranked last, not removed.
8. **Do not overlay or merge candidates of the same image.** This is the organisers' rule; compare candidates only through summary numbers.

## What it does not do

- It computes no shape measures.
- It makes no damaged copies of the ground truth for training (step 8). Those start from the raw files in `data/raw/vesicles/sample_groundtruth/`.
- It does not check that the four slot images of one lamella are identical. They are in the current data; the first slot's image is used.
- It does not normalise, denoise or background-correct images. On the five ground-truth volumes, removing slow brightness changes left the edge-contrast scores unchanged, and removing fine noise lowered their agreement with true quality.
- It does not resample to a common pixel size. Lamella images come at five pixel sizes from 19.5 to 54 nm.

## Checking your copy of the data

Run the two commands from the README, then `git status`. If `manifests/` shows no changes, your raw data and your results match the team's.
