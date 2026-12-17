# Unlabeled: method and results

Segmentation quality assessment without ground truth, for challenge 1.8 of the Machine Learning for Microscopy Hackathon. One program ranks the candidate segmentations of all three datasets, from best to worst. How to run it and what each output file means: see the [README](../README.md) and the `README.txt` in each results folder. All numbers below come from the frozen run of 17 Dec 2026 (`results/validation/report.txt`).

## Method

**3D data (vesicles and placenta).** Each candidate is described by its shape: roughness, tiny fragments, blobs, gaps, flat cut faces and, for vesicles, the share of membrane rings that are closed. Each cue is expressed relative to the other candidates of the same volume, and an extra-trees model turns the cues into a score.

- **Vesicles:** the score is the plain average of two models, so damaged copies shape half of it. One judges the shape and learned only from the 40 real candidates of the 5 volumes with ground truth. The other also uses the labelled volume and learned from those candidates plus copies in which 10%, 30% or 50% of the vesicles were deleted, so it notices missing vesicles.
  A separate placement check compares each vesicle candidate with the image and prints a warning if its contrast is below 55% of the median of its volume. In a test on the 40 candidates with ground truth, it caught all 40 when they were shifted by 2 voxels along both in-plane axes, and raised no alarm on the originals. The threshold was chosen on the same data. It cannot warn if most candidates of a volume are misplaced together.
- **Placenta:** two ground truths are too few, so the model learned from 4620 simulated examples. Blocks of tissue are damaged on purpose by cut-outs, erosion, dilation, noise, surface bites and network-like errors, each kind alone (light and heavy) and, in four extra copies per block, two or three kinds combined. Because the two ground truths are about 85% tissue and most other volumes are much sparser, the blocks also include inverted ground truth and random tissue-like patterns. The labelled volume and the overall density of the volume are used as extra cues.

**2D data (lamellae).** About 170 details per candidate describe where borders sit relative to the image edges, how rough they are and how the candidate differs from the others. A logistic regression learns what is typical of the proofread label.

**Quality alarm (lamellae only).** A ranking always has a winner, even if every candidate is poor. A second model therefore judges each label alone and estimates its Dice. Labels below the alarm limit are marked `ask_expert`, and the program names the images in which no label passes. The limit is set on training data only: 1% of the proofread labels there score below it.

**Odd patch warning (lamellae only).** In `img_0053` the program was 83% confident in a label with an obvious false vacuum patch. It now marks an answer if the chosen label has a connected region that differs from what all other candidates agree on, and that is larger than in 97% of the proofread training labels. The warning does not change the answer.

**No voting.** The organisers pointed out that combining degraded copies would recover the ground truth, which is against the purpose of the challenge. In 3D, candidates are therefore never overlaid, merged or voted on. They are only compared through summary numbers such as roughness, and labelled volume.

## Results

The tested volume or lamella is never used for training.

| Dataset | Measure | Result | Random |
|---|---|---|---|
| Vesicles (5 volumes) | Spearman with true Dice | **0.90** (0.69 to 0.98) | 0 |
| Placenta (2 volumes) | Spearman with true Dice | **0.88** (0.84 and 0.91) | 0 |
| Lamellae (169 images, about 60 lamellae) | Proofread label found | **92%**, 156 of 169 (95% CI 84% to 98%) | 25% (35% if always answering A) |

Choosing the top-ranked candidate instead of the true best costs little Dice. Vesicles: mean 0.004 over the 5 volumes, worst 0.009 (CryoET042). Placenta: mean 0.009 over the 2 volumes, worst 0.018 (WL011; WL019: 0).

**The volume, not the candidate, is the unit of evidence.** The candidates of one volume share its image and its kind of damage, so they are not independent. The evidence is therefore 5 volumes for the vesicles and 2 for the placenta, fewer than the roughly 21 training cases at which trained quality scorers already became unreliable in Zenk et al. (2025).

Most ordering mistakes are between candidates that are almost equal: in CryoET042 the top four differ by less than 0.02 Dice, and in WL011 the top six by less than 0.03.

All lamella figures below come from the original images (run of 17 Dec 2026). An earlier run on a compressed copy of the images gave 155 of 169 correct, an alarm that found 29 of 33 poor predictions (54 flagged, 18 good), and 14 odd-patch warnings. The code is the same; only the input images differ.

**Nested estimate.** When the tree settings are also chosen inside the leave-one-volume-out loop, the mean Spearman is 0.89 for vesicles (0.69 to 0.95) and 0.87 for placenta (0.84 and 0.89). The 0.89 repeats exactly with our fixed random seed; with other seeds the forests give slightly different values, so quote the vesicles as about 0.87 to 0.89. This estimate is still optimistic: only the tree settings (leaf size, number of forests) are chosen inside the loop. Which shape measures to use, the two-model average for the vesicles, and the extras that were tried and dropped (roundness, image contrast) were all chosen while looking at the same volumes. Expect lower results on the held-out volumes. Ranking by labelled volume alone gives 0.15 for vesicles but 0.74 for placenta (WL011: 0.90, above our 0.84), so for the placenta much of the signal is the amount of tissue labelled. The label-free PCA cross-check reaches 0.38 (vesicles) and only 0.12 (placenta), so its warnings are a rough hint.

**Chance check and shuffled answers (3D).** Each volume's Spearman was compared with random orders of its candidates (one-sided p-value; the volume is the unit). Vesicles: p = 0.001, 0.001, 0.0005, 0.0002 and 0.03 (CryoET042, the weakest); placenta: p = 0.002 (WL011) and 0.0003 (WL019). The mean over the volumes is far from chance for both (p < 0.000001). When the training Dice values are shuffled within each training group, the model's Spearman falls to -0.22 for vesicles (5 shuffles, -0.64 to 0.55) and -0.15 for placenta (-0.59 to 0.35), against 0.90 and 0.88 with the real answers, so the model learns real signal rather than an artefact of the setup.

**Missing vesicles.** We deleted 10%, 30% or 50% of the vesicles from candidates of held-out volumes. The mean score falls each time (-0.015, -0.046, -0.073), and the damaged copy scores below every real candidate of its volume in 29%, 71% and 97% of the cases. Without the second model this was 10% (15%). On the real candidates, the mean Spearman over four repeated runs was 0.89 with the second model and 0.87 without it.

**One type of damage left out (placenta).** Training on damaged copies carries a known risk: the damage may not look like real failures (Valindria et al., 2017; Zenk et al., 2025). It was real here. The first version trained on one kind of damage per copy. Leaving surface bites out of its training dropped WL011 from 0.78 to 0.06, so it had partly learned the type of damage. The final version adds copies with two or three kinds combined. Now the worst case is 0.57 (cut-outs or erosion left out, WL011), and 9 of the 12 tests stay at 0.79 or above, while the mean Spearman (0.88) and the nested estimate (0.87) are unchanged. On the 20 real placenta volumes the two versions pick a different winner in 11, but the old winner is always in the new top three. This was decided before the final rankings, with the rule fixed in advance; it is the one change made after the first validation. Because the mean is unchanged while 11 of 20 top picks changed, the two test volumes cannot tell which version ranks the real volumes better: the change was adopted for robustness to unseen damage, not for better rankings.

**Do the simulated placenta examples look real?** A classifier was trained to tell the simulated training examples from the 200 real placenta candidates, using exactly what the model sees (the cues as z-scores within each volume) and keeping each volume within one fold. A linear classifier cannot separate them (AUC 0.50), and no single cue can (all about 0.50). An extra-trees classifier can (AUC 0.95; 0.93 to 0.94 when every simulated group is cut to 10 candidates like the real volumes), relying most on flat cut faces, labelled volume and removed surface. So the simulated damage combines the cues in ways the real candidates do not. The model still ranks the real volumes at 0.88, but this mismatch is a limitation; the model was not changed because of it. To reproduce: `python docs/realism_check.py`.

**Quality alarm.** If an expert checks only the 20% of lamella predictions with the lowest estimates, the mean error (1 - Dice) of the rest falls from 0.044 to 0.018. The area under the risk-coverage curve is 0.017 (random order 0.044, perfect order 0.011).

**Lamella checks.** Trained on shuffled answers, the model finds the proofread label in 23.9% of images (5 shuffles, 17% to 30%), i.e. guessing, so the 92% is not memorisation. With one segmentation model left out of training, accuracy stays at 82% to 89%.

The quality alarm was tested the same way, on the 507 model predictions. It found 25 of the 33 poor ones (Dice below 0.85) and flagged 52 in total, 20 of which were good (Dice 0.90 or higher). These two limits are only for reporting and are our choice; the threshold-free measure is the AURC above. (The 3D alarm uses a single limit of 0.8.) It also flagged 3 of the 169 proofread labels. In a separate test on predictions of a segmentation model left out of training, it found 20 of the 33 (model_1: 5 of 10, model_2: 1 of 4, model_3: 14 of 19).

The odd patch warning marked 10 of the 169 answers, and 4 of these were wrong (13 answers were wrong in total). It caught both answers that were confident (at least 80%) but wrong. The idea came from looking at these mistakes, so it still needs testing on new images.

**Input check by a second program.** The team's separate preprocessing code (`segqa`) checked every vesicle and lamella file and found no problems. Its list matches ours exactly (376 of 376 vesicle candidates, 676 of 676 lamella labels), and the content of every file is identical to what it checked (same SHA-256 of the standardised mask). The placenta is not covered by that code.

To reproduce the numbers, run `python main.py evaluate` and then `python main.py validate`. To rebuild the training examples, run `python main.py train` (about 25 minutes).

## Spatial maps of likely errors

`python main.py maps` marks, in each volume's top-ranked candidate, the voxels behind the shape measures, using that candidate alone (candidates are never compared):

- **Vesicles:** membrane pieces that do not close into a ring in their slice, tiny fragments, thick blobs (a membrane is thin).
- **Placenta:** rough surface (changes when smoothed), narrow gaps, tiny fragments, flat axis-aligned cut faces.
- **Lamellae:** label borders that do not lie on a visible edge in the SEM image (one label plus its image).

Flags are summed into regions (32 x 32-voxel columns for vesicles, 64-voxel cubes for placenta), and the regions with the most flagged voxels are listed first (`results/maps/<dataset>/regions_*.csv`, figures in `results/maps/`). In the figures, the colour shows flagged voxels summed over all depths, while each numbered box is one region; for the placenta (3D cubes) the brightest column is therefore not always box 1. Example figures: `docs/figures/5_map_vesicles_CryoET042.png`, `6_map_placenta_WL011.png`, `7_map_lamella_img_0141.png`.

**Tested on the ground truth** (`results/maps/maps_report.txt`):

| Dataset | Flagged voxels/pixels are wrong ... | Candidates where flags beat the rest |
|---|---|---|
| Vesicles (40 candidates) | 1.6 times as often as the others nearby (median; thick blobs 9x, open membrane 2.4x, tiny fragments 1.2x) | 37 of 40 |
| Placenta (20 candidates) | 6.3 times as often (median; rough surface 6.8x, gaps 4.7x, fragments 4.7x, flat cuts 3.1x) | 20 of 20 |
| Lamellae (507 model labels) | near borders without an image edge: 2.6 times as often as near borders with one (median) | 504 of 507 |

The maps tell an expert **what kind** of problem sits **where**. As a way of choosing **which regions** to check they add little for the vesicles: the 5 regions with the most flags hold 25% of a candidate's errors, about the same as the 5 regions with the most label (24%; random regions 8%). Ranking regions by the share of flagged voxels instead was worse than random (3%), so counts are used. The maps cannot show errors far from the candidate, such as whole missed vesicles; for those, the labelled-volume measure and the deleted-vesicle test above apply.

## Review strategy

`results/review_priority.csv` lists, across all three datasets, what an expert should check, in order. Expert time goes first to places where a wrong result would actually be used:

1. **Tier 1, nothing usable** (2 items): lamella images where no label passes the quality alarm (img_0015, img_0112); vesicle top picks flagged by the placement check (none in this run).
2. **Tier 2, the top pick is doubtful** (17 items): the chosen lamella label is flagged by the alarm, has a region no other label has, or has confidence below 0.5; 3D volumes where the label-free PCA cross-check disagrees with our order (CryoET002).
3. **Tier 3, where to look** (381 items): the flagged regions of each 3D top pick, most flags first; then flagged lamella labels that are not the top pick.

Within a ROI the ranking itself is the first triage: experts only need the top pick unless it lands in tier 1 or 2. For the lamellae, checking the 10% of labels the alarm flags removes most poor labels (25 of 33; AURC 0.017 against 0.044 for a random order). The 3D scores cannot rank volumes against each other (the 3D alarm failed), so for 3D the tiers rely on warnings and maps, not on a quality estimate.

## Versions compared

Every change tried after the first full version, tested on the same few volumes with ground truth. Listing them shows how much choosing was done on that data.

| # | What was tried | Result | Decision |
|---|---|---|---|
| 1 | First full version: shape measures, z-scores within each volume, extra-trees for 3D, logistic regression for the lamellae | Vesicles 0.90, placenta 0.88, lamellae 92% | Base of the final method |
| 2 | Image contrast as a model input (vesicles) | Better in 1 of 5 volumes (CryoET008 0.74 to 0.83), the other 4 unchanged | Not kept; used only as a placement warning. The vesicle rule (better in every volume) was stricter than the later placenta rule (no volume worse), under which it would have passed; it was not re-added after the fact |
| 3 | 3D quality alarm (estimate each candidate's quality alone) | About 0.78 whatever share of vesicles was missing | Failed; 3D scores are relative only |
| 4 | Placenta damage kinds combined (was one kind per copy) | Mean unchanged (0.88, nested 0.87); worst left-out damage 0.06 to 0.57 | Kept, by a rule fixed before the run |
| 5 | Changing the lamella model after studying its 13 mistakes | 12 of 13 picked a label with Dice of at least 0.95; 8 come from 2 lamellae | Not changed: a fix would be tuned on the mistakes |
| 6 | Map regions ranked by share of flagged voxels | Worse than random (3% of errors in the top 5 regions) | Ranked by count instead |
| 7 | Edge contrast as a placenta measure | +0.16 and -0.38 on the two volumes | Not kept (rule fixed before the test) |

Roundness and size of the vesicles, and brightness cues for the lamellae, were also tried and dropped (see Limitations). Iterations made by the team before version 1 are not listed here.

## Limitations

- **The 3D scores use only the segmentations, not the images.** Ten image-based cues were tested on the seven volumes with ground truth. None followed the true quality reliably, so they do not affect the ranking. For vesicles, the placement check above covers the main risk. For the placenta, the contrast was too weak for such a check, so a well-shaped segmentation in the wrong place would not be noticed. A later test (iteration 7) tried the team's edge-contrast measure from the preprocessing code (does a mask's border sit on a brightness step?) on the 20 real candidates of WL011 and WL019. It followed the true Dice weakly and in opposite directions (Spearman +0.16 and -0.38), so it was not added. It could not have been trained anyway: the placenta training examples are damaged blocks, partly inverted or random, with no matching image.
- **Validation is small.** Five and two volumes leave a wide uncertainty, and several versions were compared on them, so expect somewhat lower results on the held-out volumes. With 8 candidates a single volume's Spearman is uncertain: it must reach about 0.64 to stand clear of chance at 5% one-sided, or about 0.74 two-sided. The weakest vesicle volume (CryoET042, 0.69, p = 0.03) passes only the one-sided test (see the chance check above).
- **Spearman is not the only measure reported**, because rank correlation alone can hide costly mistakes at the top: the Dice lost at the top pick, the near-ties, the lamella accuracy and the AURC are reported with it. On simulated placenta volumes the mean Spearman is also about 0.85 to 0.88.
- **The vesicle score depends on closed rings.** It suits membrane labels, not filled vesicles.
- **Dice is not the whole story.** The share of vesicles found (object F1) and Dice often disagree: their mean Spearman over the five volumes is 0.51.
- Scores are only comparable within one volume, not between volumes.
- The 3D models learned the kinds of damage in this challenge (see the test above). Other errors may be ranked badly.
- The lamella model partly recognises the annotator's style, so its confidence is not a quality score.
- **There is no quality alarm for the 3D data.** A 3D alarm was built and tested on held-out volumes and failed for both datasets. Vesicles: it flagged 0 of 61 poor candidates (real ones and copies with up to 50% of the vesicles deleted) and estimated about 0.78 whatever share was missing. Placenta: the one poor candidate (true Dice 0.73) was estimated at 0.89. The reason: vesicle estimates ranged only from 0.71 to 0.86 against limits of 0.68 to 0.72, and their median stayed at about 0.78 whether 0, 10, 30 or 50% of the vesicles were deleted. Cues taken as shares of a candidate's own size cannot see missing objects, and raw labelled volume has no common scale between tomograms, so the estimator does not see the damage; recalibration would not help, because the estimates carry no order to stretch. So the 3D scores are relative only: they order candidates within a volume but cannot say alone whether a candidate is good.
- Brightness cues for false patches in the lamellae were tested and dropped: the patch in `img_0053` is too close in brightness to real vacuum, and accuracy did not improve.
- Roundness and size of the vesicles were tested as extra cues. Alone, roundness is among the best cues (0.42), but it hardly adds to the ring cues (0.86 to 0.88, averaged over five runs), so it is not used.
- The spatial maps flag likely errors but, for the vesicles, pick review regions no better than "where most label is" (see Spatial maps).
- The lamella source dataset (Zenodo record 21804785) was not used, as required by the rules.
