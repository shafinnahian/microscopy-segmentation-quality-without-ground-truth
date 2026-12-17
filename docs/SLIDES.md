# Slides: requirements, layout and script (2 minutes, 3 slides)

All content comes from `docs/PRESENTATION_SOURCE.md`. Change a fact there first.

## 1. Requirements that follow from the brief

| Requirement | What it means for the slides |
|---|---|
| 2 minutes, calm pace | Script of about 220 words; at most about 20 words of text on any slide |
| Problem statement as short as possible | No separate problem slide. The problem is one line at the top of slide 1 |
| Method takes the most time, per dataset | Slide 2 is the longest. Three columns, one per dataset, each going from limitation to model |
| Results: good and bad, with why | Slide 3 is split into "What worked" and "What did not", with one "because" line each |
| Clear direction per dataset | The same three columns, in the same order (vesicles, placenta, lamellae), on every slide |

## 2. Design layout

**Palette, one meaning per colour, the same on all slides**

| Colour | Hex | Role |
|---|---|---|
| Cream | `#F8F6EE` | Background |
| Ink (added) | `#2B2B2B` | All body text, axes and labels; contrast 13 : 1 on cream |
| Olive | `#6B7F5B` | "Works / ours": our results, headings of "What worked" |
| Terracotta | `#C96F4F` | "Limitation / look here": at most two uses per slide |
| Sand | `#D9C9B2` | Baselines, column panels, secondary items, with ink text on top |

**Rules that come from the contrast check**

- Olive (4.0 : 1) and terracotta (3.3 : 1) on cream only for text of 24 pt or larger. Body text is always ink.
- Never put sand text on cream (1.5 : 1).
- Olive and terracotta look alike in greyscale and to red-green colour-blind viewers (1.2 : 1). Wherever both appear, also mark the difference with a word ("worked" / "did not"), an icon (✓ / ✗) or position (left / right).

**Grid and type**

- 16:9 format and one sans-serif family (Inter, Source Sans or Helvetica).
- The headline is a full sentence in the same place on every slide: 32–36 pt, ink or olive.
- Body text 24 pt or larger; big numbers 60–72 pt with a 20 pt label underneath.
- Three equal columns with the same margins on slides 1–3, so the eye finds the same dataset in the same place.
- Footer on every slide: team name, "Challenge 1.8", slide number (14 pt, ink at 60% opacity).

## 3. Slide by slide

### Slide 1: Problem and data (about 0:00–0:15)

- **Headline:** "Ranking segmentations without the correct answer"
- **One line under it:** "Experts can't check every segmentation by hand."
- **Three columns:** one real image per dataset, with one candidate outlined, and a scale bar where the image has one.
  - Under each image, the counts in ink, e.g. "Vesicles · cryo-ET 3D · 47 volumes · 5 with truth"; "Placenta · synchrotron CT 3D · 20 volumes · 2 with truth"; "Lamellae · FIB-SEM 2D · 169 images · answer key".
  - "5 with truth" and "2 with truth" in terracotta: they are the limitation the rest of the talk answers.
- **Assets needed:** one image per dataset, e.g. the middle slices from `python main.py look`.

### Slide 2: One limitation, one model per dataset (about 0:15–1:15)

- **Headline:** "Each candidate is judged on its own shape"
- **A thin band across the top** (sand panel, ink text): "Rule: in 3D, no comparing or voting between candidates".
- **Three columns, each with the same three rows:**

  | | Vesicles | Placenta | Lamellae |
  |---|---|---|---|
  | Limitation (terracotta label) | Shape can't see missing vesicles | Only 2 ground truths | Which label was proofread? |
  | Model (olive, bold) | 2 extra-trees models, averaged | Extra-trees on 4,620 damaged copies | Logistic regression |
  | What it learns from (ink) | Shape + labelled amount | Damage we made, with known quality | About 170 measures per label |

- **Optional:** a small icon per model (tree icon for extra-trees, an S-curve for logistic regression). It helps the listener keep the two model types apart.

### Slide 3: What worked, what did not (about 1:15–2:00)

- **Headline:** "Strong rankings, but only relative in 3D"
- **Left half, "What worked ✓" (olive heading):**
  - three big numbers in olive: **0.90** vesicles · **0.88** placenta · **92%** lamellae;
  - under each, in ink: "Spearman, 5 held-out volumes", "Spearman, 2 held-out volumes", "proofread label found (shuffled answers: 24%)";
  - "because" line: "Errors show up in shape, compared within each volume."
- **Right half, "What did not ✗" (terracotta heading), three short lines in ink:**
  - "Tested on only 5 and 2 volumes"
  - "Placenta: labelled amount alone gives 0.74"
  - "3D quality alarm failed: scores order candidates, can't judge them"
  - "because" line: "Shape alone can rank, but not say if the best is good."
- **Optional chart instead of the big numbers:** a simplified `1_results.png`, redrawn in the palette (ours in olive, baselines in sand) and without the old "Maestro" title.

## 4. Script (about 220 words)

Say numbers as written: "nought point nine", "ninety-two percent".

**Slide 1 (about 15 s)**
> Experts can't check every automatic segmentation by hand. So our task is to rank candidate segmentations of each image from best to worst, without the correct answer.

**Slide 2 (about 60 s)**
> One rule shaped everything: in 3D we may not compare or vote between candidates. So each candidate is judged on its own shape, like roughness, fragments and gaps, relative to the others in its volume.
>
> Vesicles have five labelled volumes. We use extra-trees, an ensemble of decision trees, and average two models: one reads shape, the other checks how much is labelled, so missing vesicles get noticed.
>
> Placenta has only two labelled volumes, too few to learn from. So the same kind of model learns from about four thousand six hundred damaged copies we made, where the quality is known.
>
> Lamellae come with an answer key, so the task becomes: which label did a person proofread? There, a strongly regularised logistic regression works best.

**Slide 3 (about 45 s)**
> The good: on data never used in training, vesicles reach a Spearman of 0.90, placenta 0.88, and lamellae find the proofread label 92 percent of the time. It works because these errors show up in shape.
>
> The bad: we test on only five and two volumes, and for placenta the labelled amount alone gives 0.74. Shape can order candidates, but not say whether the best one is good, so our 3D quality alarm failed.

## 5. Rehearsal checks

- Time two full read-throughs out loud. If either goes over 1:55, cut in this order:
  1. "like roughness, fragments and gaps";
  2. "an ensemble of decision trees";
  3. "where the quality is known".
- Change slides on the first word of the next part, not after a pause.
- Check the slides on the real screen or projector: cream and sand fade on projectors.
- Print one slide in greyscale. "What worked" and "What did not" must still be clearly different.
