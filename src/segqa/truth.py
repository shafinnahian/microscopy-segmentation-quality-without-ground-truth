"""True quality of candidates where an answer exists. Outputs belong under `data/truth/` only."""

from pathlib import Path

import cc3d
import numpy as np
import pandas as pd
import tifffile

from segqa.validate import standardise


def dice(a: np.ndarray, b: np.ndarray) -> float:
    """Dice overlap of two 0/1 masks; NaN when both are empty."""
    total = int(a.sum()) + int(b.sum())
    return float("nan") if total == 0 else 2 * int((a & b).sum()) / total


def class_dice(mask: np.ndarray, reference: np.ndarray) -> float:
    """Mean Dice over the non-background classes present in either mask; NaN when there are none."""
    classes = np.union1d(mask, reference)
    scores = [dice(mask == c, reference == c) for c in classes[classes > 0]]
    return float(np.mean(scores)) if scores else float("nan")


def object_f1(mask: np.ndarray, reference: np.ndarray) -> float:
    """F1 over 26-connected objects, matched when IoU exceeds 0.5; 1 when both masks are empty."""
    found, n_found = cc3d.connected_components(mask, connectivity=26, return_N=True)
    true, n_true = cc3d.connected_components(reference, connectivity=26, return_N=True)
    if n_found + n_true == 0:
        return 1.0
    overlap = (found > 0) & (true > 0)
    pairs, shared = np.unique(np.stack([found[overlap], true[overlap]]), axis=1, return_counts=True)
    union = np.bincount(found.ravel())[pairs[0]] + np.bincount(true.ravel())[pairs[1]] - shared
    return 2 * int((shared / union > 0.5).sum()) / (n_found + n_true)


def _vesicles(raw: Path, manifest: pd.DataFrame) -> pd.DataFrame:
    """Dice and object F1 against `sample_groundtruth/<roi>_gt.tif*`, for ROIs that have one."""
    rows = []
    for roi, group in manifest[manifest.valid].groupby("roi"):
        path = next((raw / "sample_groundtruth").glob(f"{roi}_gt.tif*"), None)
        if path is None:
            continue
        reference = standardise(tifffile.imread(path), n_labels=2)
        for row in group.itertuples():
            mask = standardise(tifffile.imread(raw / row.source), n_labels=2)
            if mask.shape != reference.shape:  # possible only when the image could not be read
                continue
            scores = {"dice": dice(mask, reference), "object_f1": object_f1(mask, reference)}
            rows.append({"roi": roi, "candidate": row.candidate, **scores})
    return pd.DataFrame(rows)


def _lamellae(raw: Path, manifest: pd.DataFrame) -> pd.DataFrame:
    """Origin of every label from `key.csv`, and its class Dice against the proofread label."""
    if not (raw / "key.csv").is_file():
        return pd.DataFrame()
    key = pd.read_csv(raw / "key.csv", dtype=str)
    key = key.melt("image_id", var_name="slot", value_name="origin")
    origin = pd.read_csv(raw / "labels.csv", dtype=str).merge(key, on=["image_id", "slot"])
    table = manifest.merge(origin, left_on="source", right_on="label", validate="one_to_one")
    if len(table) != len(manifest):
        raise ValueError("key.csv does not cover every candidate")
    rows = []
    for roi, group in table.groupby("roi"):
        proofread = group[group.origin == "proofread"]
        if len(proofread) != 1:
            raise ValueError(f"{roi}: expected exactly one proofread label, found {len(proofread)}")
        usable = proofread.valid.iloc[0]
        reference = tifffile.imread(raw / proofread.source.iloc[0]) if usable else None
        for row in group.itertuples():
            score = float("nan")
            if usable and row.valid:
                mask = tifffile.imread(raw / row.source)
                if mask.shape == reference.shape:  # can differ only when the image is unreadable
                    score = class_dice(mask, reference)
            rows.append(
                {"roi": roi, "candidate": row.candidate, "origin": row.origin, "dice": score}
            )
    return pd.DataFrame(rows)


BUILDERS = {"lamellae": _lamellae, "vesicles": _vesicles}


def build(dataset: str, raw: Path, manifest: pd.DataFrame) -> pd.DataFrame:
    """Return the truth table of `dataset`; empty when the raw folder holds no answers."""
    return BUILDERS[dataset](raw, manifest)
