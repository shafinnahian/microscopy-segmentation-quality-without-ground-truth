# Presentation source: what the 2-minute talk must say, and where each fact comes from

This is the master source for the slides (`docs/SLIDES.md`) and the spoken script.
Every fact here points to the document it comes from. If a number changes there,
change it here first, then in the slides and script.

**Sources**

| Short name | Document |
|---|---|
| Challenge | `challenge.txt` (organisers' brief, challenge 1.8) |
| Method | `docs/METHOD_AND_RESULTS.md` (frozen run of 17 Dec 2026) |
| Iterations | `ITERATIONS_AND_DECISIONS.pdf` (how the method came together) |
| Valency | `docs/VALENCY.md` |
| Figures | `docs/figures/` |

## 1. Diagnosis of the brief

**What the presenter asked for**

1. Two minutes in total, spoken at a normal pace, a little slower than usual.
2. A short problem statement: get through it as fast as possible.
3. Methodology takes the most time. For each of the three datasets, say what limits it and which model handles that limit, so the direction taken for each dataset is clear.
4. Results: the good and the bad, and *why* each happened (achievements and limitations).
5. End there.

**What this means in practice**

- **Word budget.** A calm speaker who pauses to think manages about 110 to 120 words a minute. Two minutes is therefore **about 220 to 240 spoken words**, including the slide changes. Anything beyond that must be cut, not spoken faster.
- **Time split.**

  | Part | Time | Words |
  |---|---|---|
  | Problem | about 10 s | about 25 |
  | Method, three datasets | about 60 s | about 125 |
  | Results, good and bad | about 45 s | about 75 |
  | Margin for pauses and slide changes | about 5 s | — |

- **One message per dataset.** The listener must leave knowing three pairs: vesicles → two tree models; placenta → trees trained on damage we made; lamellae → logistic regression.
- **"Why" must be one clause each, not a paragraph.** There is no time to explain the validation design.

**A correction to the brief.** The models are not "decision trees and linear regression":

- **3D data (vesicles, placenta):** *extra-trees*, an ensemble of 500 randomised decision trees, used as a regressor.
- **Lamellae:** *logistic* regression, a classifier, not linear regression. It decides which of the four labels is the proofread one.

Saying "linear regression" on stage would be a factual error that a judge could catch.

## 2. The challenge's expected outputs, and what goes into two minutes

| Expected output (Challenge) | What we have (Method) | In the talk? |
|---|---|---|
| Automated quality assessment without ground truth | Shape-based scores; lamella Dice estimate and alarm | Yes, as the method |
| Ranking of all predictions per tomogram | Three ranking CSVs, checked by `python main.py check` | Yes, as the results |
| Quality metrics and/or spatial maps of likely errors | Maps: flagged spots are wrong 1.6x, 6.3x and 2.6x as often as the rest | **Cut.** Keep for questions |
| Strategy for prioritising expert review | Three tiers: 2, 17 and 381 items | **Cut.** Keep for questions |

Cutting maps and the review strategy is a deliberate time decision. Both are delivered and documented, so they can be answered in questions.

## 3. Fact sheet per dataset

### Vesicles (cryo-ET, 3D)

- **Data:** 47 tomograms, up to 8 candidates each, 5 with ground truth (Challenge).
- **Limitation:**
  - The organisers ruled out voting or overlaying candidates, because they are degraded copies of the ground truth (Iterations §1).
  - Shape measured as shares of size cannot see missing vesicles (Iterations §3).
- **Approach:**
  - Shape measures (closed membrane rings per slice, broken arcs, fragments, roughness, thick blobs), each z-scored against the other candidates of the same volume.
  - The score averages two extra-trees models. One learned shape from the 40 real candidates. The other also sees the labelled volume and learned from copies with 10%, 30% or 50% of the vesicles deleted (Method).
- **Why this design:** without the second model, a copy with vesicles deleted scored below every real candidate only 10–15% of the time. With it, 29%, 71% and 97% (Method).
- **Result:** Spearman with true Dice **0.90** (0.69 to 0.98); nested 0.89. Choosing our top pick costs 0.004 Dice on average (Method).

### Placenta (synchrotron CT, 3D)

- **Data:** 20 tomograms, up to 10 candidates each, 2 with ground truth (Challenge).
- **Limitation:** two ground truths are too few to learn from (Method).
- **Approach:** extra-trees trained on **4,620 simulated examples**: blocks of ground truth damaged on purpose (cut-outs, erosion, dilation, noise, surface bites, network-like errors), alone and combined. The model predicts each candidate's position within its volume (Method).
- **Why combined damage:** with one damage type per copy, leaving surface bites out of training dropped WL011 from 0.78 to 0.06. Combining types raised the worst case to 0.57 (Method; Iterations §4).
- **Result:** Spearman **0.88** (0.84 and 0.92); nested 0.87 (Method).

### Lamellae (cryo-FIB SEM, 2D)

- **Data:** 169 images, 4 labels each, with an answer key (Challenge).
- **Limitation, which also changed the question:** three labels come from models and one was proofread by a person. Ranking is mostly "which one was proofread?" (Iterations §6). There are about 170 measures for only 169 images, so overfitting is a risk.
- **Approach:**
  - Logistic regression with strong regularisation (C = 0.01).
  - Images of the same lamella are never split between training and testing.
  - A second model estimates each label's Dice for a quality alarm (Method).
- **Result:**
  - The proofread label is found in **92%** of images (156 of 169; 95% CI 84–98%), against 25% for guessing and 23.9% when trained on shuffled answers.
  - The alarm finds 25 of the 33 poor labels; AURC 0.017 against 0.044 for random order (Method).

## 4. Results: the good, the bad, and why

**The good, and why it worked**

| Achievement | Why |
|---|---|
| Vesicles 0.90, placenta 0.88, on volumes never used in training | The candidates' errors show up in shape (roughness, fragments, broken rings), and each measure is compared within its own volume |
| Lamellae 92%, against 24% with shuffled answers | Strong regularisation and keeping lamellae whole in testing stop memorisation; the shuffled test proves it |
| Top pick costs only 0.004 Dice (vesicles) | Most ranking mistakes are between near-equal candidates |
| The placenta model survives unseen damage types (worst case 0.57, up from 0.06) | We tested for it on purpose, then trained on combined damage |

**The bad, and why it happened**

| Limitation | Why |
|---|---|
| Only 5 and 2 test volumes; the nested estimates (0.89, 0.87) are still optimistic | The challenge gives few ground truths, and the design choices were made on the same volumes |
| For the placenta, labelled amount alone already gives 0.74 (0.90 in WL011, above our 0.84) | Much of the placenta signal is simply how much tissue is labelled |
| **The 3D quality alarm failed:** it flagged 0 of 61 poor vesicle candidates and estimated about 0.78 for every candidate | Shape compared within a volume can *order* candidates but cannot tell whether the best one is actually good; 3D scores are relative only |
| No image-based measure in 3D | Ten image cues were tested and none followed true quality |

## 5. Things not to say

- "Linear regression": it is **logistic** regression.
- "Decision tree" on its own: it is an **extra-trees ensemble** of decision trees.
- "Maestro": the method's old name. It still appears in `docs/figures/1_results.png`; redraw that figure or crop the title before using it.
- "Significant" or "proven": with 5 and 2 volumes, say "on held-out volumes".
- Do not call the 3D scores a quality estimate. They are a ranking within a volume.

## 6. Backup for questions (not spoken)

- **Maps:** flagged spots are wrong 1.6x (vesicles), 6.3x (placenta) and 2.6x (lamellae) as often as the rest. For vesicles they pick review regions no better than "where most label is" (Method).
- **Review strategy:** tier 1 has 2 items, tier 2 has 17 and tier 3 has 381. Checking the 10% of lamella labels the alarm flags removes 25 of the 33 poor ones (Method).
- **Chance check:** the weakest vesicle volume, CryoET042 at 0.69, has p = 0.035, one-sided (Iterations §8).
- **Odd-patch warning (lamellae):** marked 10 answers, 4 of them wrong, and caught both confident-but-wrong answers (Method).
- **Literature:** found and read through Valency (Bond). The placenta damage test came from Valindria et al.'s warning about simulated damage (Valency §4).
