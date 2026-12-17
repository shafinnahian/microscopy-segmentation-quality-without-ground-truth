"""Check every image and candidate of a dataset and record what was found. Nothing is rewritten."""

import hashlib
import json
import math
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd
import tifffile

from segqa import validate
from segqa.validate import Issue


class Spec(NamedTuple):
    """What a dataset's files must look like."""

    ndim: int
    n_labels: int
    pixel_size_nm: float  # used when the image file does not state one


SPECS = {
    "lamellae": Spec(ndim=2, n_labels=5, pixel_size_nm=float("nan")),
    "vesicles": Spec(ndim=3, n_labels=2, pixel_size_nm=1.584),
}


def pixel_size_nm(path: Path) -> float | None:
    """Pixel size from a JSON image description; None when not stated, NaN when not square."""
    with tifffile.TiffFile(path) as tif:
        description = tif.pages[0].description
    try:
        size = json.loads(description)["pixel_size"]
        x, y = float(size["x"]), float(size["y"])
    except (ValueError, KeyError, TypeError):
        return None
    return round(x * 1e9, 4) if math.isclose(x, y) else float("nan")


def _read(path: Path, code: str, check: Callable) -> tuple[np.ndarray | None, list[Issue]]:
    """Read and check one file; the array is None when it is unreadable or has an error."""
    try:
        array = tifffile.imread(path)
    except Exception as error:  # a damaged file must not stop the other ROIs
        return None, [Issue("error", code, str(error))]
    issues = check(array)
    return (None if validate.has_error(issues) else array), issues


def _image(source: Path | None, spec: Spec) -> tuple[dict, list[Issue]]:
    """Check one image; return its manifest fields and issues."""
    fields = dict(image_ok=False, shape=None, image_dtype=None, pixel_size_nm=spec.pixel_size_nm)
    if source is None:
        return fields, [Issue("error", "image_missing")]
    image, issues = _read(source, "image_unreadable", partial(validate.check_image, ndim=spec.ndim))
    if image is None:
        return fields, issues
    if image.min() == image.max():
        issues.append(Issue("warning", "flat_image"))
    stated = pixel_size_nm(source)
    pixel_size = spec.pixel_size_nm if stated is None else stated
    if np.isnan(pixel_size):
        issues.append(Issue("warning", "pixel_size_unknown"))
    found = dict(image_ok=True, shape=image.shape, image_dtype=str(image.dtype))
    return fields | found | {"pixel_size_nm": pixel_size}, issues


def _mask(source: Path, spec: Spec, shape: tuple | None) -> tuple[str | None, list[Issue]]:
    """Check one candidate against the image `shape`; return a hash of its content and issues."""
    check = partial(validate.check_mask, shape=shape, ndim=spec.ndim, n_labels=spec.n_labels)
    mask, issues = _read(source, "mask_unreadable", check)
    if mask is None:
        return None, issues
    mask = np.ascontiguousarray(validate.standardise(mask, spec.n_labels))
    digest = hashlib.sha256(f"{mask.dtype}{mask.shape}".encode())
    digest.update(mask)
    return digest.hexdigest()[:16], issues


def _roi(raw: Path, spec: Spec, rows: pd.DataFrame) -> tuple[list, list]:
    """Check one ROI; return its manifest records and issues."""
    roi = rows.roi.iloc[0]
    image = rows.image.iloc[0]
    fields, found = _image(None if pd.isna(image) else raw / image, spec)
    issues = [issue._replace(roi=roi) for issue in found]
    records, seen = [], set()
    for row in rows.itertuples(index=False):
        digest, found = _mask(raw / row.source, spec, fields["shape"])
        if digest is not None and digest in seen:
            found.append(Issue("warning", "duplicate_candidate"))
        seen.add(digest)
        issues += [issue._replace(roi=roi, candidate=row.candidate) for issue in found]
        records.append({**row._asdict(), **fields, "valid": digest is not None, "hash": digest})
    return records, issues


def run(
    dataset: str, raw: Path, manifest: pd.DataFrame, workers: int
) -> tuple[pd.DataFrame, list[Issue]]:
    """Check every ROI of `manifest`; return the manifest with check results, and the issues."""
    groups = [rows for _, rows in manifest.groupby("roi")]
    with ProcessPoolExecutor(workers) as pool:
        results = list(pool.map(partial(_roi, raw, SPECS[dataset]), groups))
    records = [record for roi_records, _ in results for record in roi_records]
    issues = [issue for _, roi_issues in results for issue in roi_issues]
    table = pd.DataFrame(records)
    table["shape"] = table["shape"].map(lambda s: s and "x".join(map(str, s)))
    return table, issues
