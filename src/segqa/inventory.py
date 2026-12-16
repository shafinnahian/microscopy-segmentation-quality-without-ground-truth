"""Build the manifest of a dataset: one row per candidate mask, with no truth in it."""

import hashlib
from pathlib import Path

import pandas as pd

from segqa.validate import Issue

SEED = "segqa-v1"
COLUMNS = ["roi", "candidate", "group", "split", "image", "source"]
# The lamella held out for the final test. Picked once by seeded hash and then fixed by name,
# so that adding data can never move a batch between tuning and testing.
LOCKED_TEST_GROUP = "batch_01"


def _tiffs(folder: Path, pattern: str) -> list[Path]:
    files = (p for p in folder.glob(pattern) if not p.name.startswith("."))
    return sorted(p for p in files if p.suffix.lower() in {".tif", ".tiff"})


def _vesicles(raw: Path) -> tuple[pd.DataFrame, list[Issue]]:
    """Candidates are `segmentations/<roi>_pred_<n>.tif`; each tomogram is its own group."""
    image_files = _tiffs(raw / "image", "*")
    images = {p.stem: p.relative_to(raw).as_posix() for p in image_files}
    if len(images) != len(image_files):
        raise ValueError("image/ holds two files for the same tomogram")
    masks = _tiffs(raw / "segmentations", "*_pred_*")
    rois = [p.name.split("_pred_")[0] for p in masks]
    frame = pd.DataFrame(
        {
            "roi": rois,
            "group": rois,
            "split": "dev",
            "image": [images.get(roi) for roi in rois],
            "source": [p.relative_to(raw).as_posix() for p in masks],
        }
    )
    orphans = sorted(set(images) - set(rois))
    return frame, [Issue("warning", "no_candidates", roi=roi) for roi in orphans]


def _lamellae(raw: Path) -> tuple[pd.DataFrame, list[Issue]]:
    """Candidates are the rows of `labels.csv`; images of one lamella (batch folder) are a group."""
    labels = pd.read_csv(raw / "labels.csv", dtype=str).sort_values(["image_id", "slot"])
    if labels[["image_id", "slot", "image", "label"]].isna().any(axis=None):
        raise ValueError("labels.csv has empty cells")
    if labels.duplicated(["image_id", "slot"]).any():
        raise ValueError("labels.csv lists the same image_id and slot more than once")
    group = labels["image"].str.extract(r"(?:^|/)(batch_[^/]+)/")[0]
    if group.isna().any() or (group.groupby(labels["image_id"]).nunique() > 1).any():
        raise ValueError("labels.csv must place every image_id under exactly one batch_* folder")
    issues = []
    if LOCKED_TEST_GROUP not in set(group):
        issues.append(Issue("warning", "no_locked_test_group", LOCKED_TEST_GROUP))
    frame = pd.DataFrame(
        {
            "roi": labels["image_id"],
            "group": group,
            "split": group.map(lambda g: "locked_test" if g == LOCKED_TEST_GROUP else "dev"),
            "image": labels.groupby("image_id")["image"].transform("first"),
            "source": labels["label"],
        }
    )
    return frame, issues


BUILDERS = {"lamellae": _lamellae, "vesicles": _vesicles}


def build(dataset: str, raw: Path) -> tuple[pd.DataFrame, list[Issue]]:
    """Return the manifest of `dataset` found under `raw`, and any inventory issues."""
    frame, issues = BUILDERS[dataset](raw)
    if frame.empty:
        raise ValueError(f"no {dataset} candidates found under {raw}")
    digests = (SEED + ":" + frame.roi + ":" + frame.source).map(
        lambda key: hashlib.sha1(key.encode()).hexdigest()
    )
    frame["candidate"] = "c" + digests.str[:10]
    if frame["candidate"].duplicated().any():
        raise ValueError("candidate IDs collide; change SEED")
    sizes = frame.groupby("roi").size()
    issues += [
        Issue("warning", "few_candidates", str(n), roi=roi) for roi, n in sizes.items() if n < 2
    ]
    return frame.sort_values(["roi", "candidate"], ignore_index=True)[COLUMNS], issues
