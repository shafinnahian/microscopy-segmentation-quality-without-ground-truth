"""Checks on raw images and masks, and the one permitted change: standardising the labels."""

from typing import NamedTuple

import numpy as np


class Issue(NamedTuple):
    """One finding: an `error` makes an image or candidate unusable, a `warning` does not."""

    level: str
    code: str
    detail: str = ""
    roi: str = ""
    candidate: str = ""


def has_error(issues: list[Issue]) -> bool:
    """Whether any issue is an error."""
    return any(issue.level == "error" for issue in issues)


def check_image(image: np.ndarray, ndim: int) -> list[Issue]:
    """Check that an image has the expected dimensions, some pixels and only finite values."""
    if image.ndim != ndim or image.size == 0:
        return [Issue("error", "image_ndim", f"shape {image.shape}, expected {ndim}D")]
    if not np.isfinite(image).all():
        return [Issue("error", "image_not_finite")]
    return []


def standardise(mask: np.ndarray, n_labels: int) -> np.ndarray:
    """Labels as uint8; with two labels everything above 0 becomes 1 (step 2 of the plan)."""
    return (mask > 0 if n_labels == 2 else mask).astype(np.uint8)


def check_mask(
    mask: np.ndarray, shape: tuple[int, ...] | None, ndim: int, n_labels: int
) -> list[Issue]:
    """Check a mask's dimensions, its image `shape` (when the image is usable) and its labels."""
    if mask.ndim != ndim or (shape is not None and mask.shape != shape):
        return [Issue("error", "shape_mismatch", f"{mask.shape}, image {shape}, expected {ndim}D")]
    values = np.unique(mask)
    issues = []
    if not np.isin(values, np.arange(n_labels)).all():
        detail = f"values {values[:8].tolist()}"
        countable = np.isfinite(values).all() and (values == np.abs(np.floor(values))).all()
        if n_labels != 2 or not countable:
            return [Issue("error", "bad_labels", detail)]
        issues.append(Issue("warning", "not_binary", detail))
    labels = np.unique(standardise(values, n_labels))
    if len(labels) == 1:
        issues.append(Issue("warning", "constant_mask", f"all {labels[0]}"))
    return issues
