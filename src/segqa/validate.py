"""Checks on raw images and masks. Nothing here repairs data."""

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
    """Check that an image has the expected dimensions and only finite values."""
    if image.ndim != ndim:
        return [Issue("error", "image_ndim", f"{image.ndim}D, expected {ndim}D")]
    if not np.isfinite(image).all():
        return [Issue("error", "image_not_finite")]
    return []


def check_mask(
    mask: np.ndarray, shape: tuple[int, ...] | None, ndim: int, n_labels: int
) -> list[Issue]:
    """Check a mask's dimensions, its image `shape` (when the image is usable) and its labels."""
    if mask.ndim != ndim or (shape is not None and mask.shape != shape):
        return [Issue("error", "shape_mismatch", f"{mask.shape}, image {shape}, expected {ndim}D")]
    values = np.unique(mask)
    if not np.isin(values, np.arange(n_labels)).all():
        return [Issue("error", "bad_labels", f"values {values[:8].tolist()}")]
    if len(values) == 1:
        return [Issue("warning", "constant_mask", f"all {values[0]}")]
    return []
