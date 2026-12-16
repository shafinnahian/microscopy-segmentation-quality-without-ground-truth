"""Check every ROI and write its processed copy: a normalised image and lossless masks."""

from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path
from typing import NamedTuple

import numpy as np
import pandas as pd
import tifffile

from segqa import io, validate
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


def _read(path: Path, code: str, check: Callable) -> tuple[np.ndarray | None, list[Issue]]:
    """Read and check one file; the array is None when it is unreadable or has an error."""
    try:
        array = tifffile.imread(path)
    except Exception as error:  # a damaged file must not stop the other ROIs
        return None, [Issue("error", code, str(error))]
    issues = check(array)
    return (None if validate.has_error(issues) else array), issues


def _image(source: Path | None, target: Path, spec: Spec) -> tuple[dict, list[Issue]]:
    """Check one image and write its normalised copy; return its manifest fields and issues."""
    fields = {"image_ok": False, "shape": None, "pixel_size_nm": spec.pixel_size_nm}
    image, issues = None, [Issue("error", "image_missing")]
    if source is not None:
        check = partial(validate.check_image, ndim=spec.ndim)
        image, issues = _read(source, "image_unreadable", check)
    if image is None:
        target.unlink(missing_ok=True)
        return fields, issues
    normalised, low, high = io.normalise(image)
    if low == high:
        issues.append(Issue("warning", "flat_image"))
    io.write_image(target, normalised)
    stated = io.pixel_size_nm(source)
    pixel_size = spec.pixel_size_nm if stated is None else stated
    return {"image_ok": True, "shape": image.shape, "pixel_size_nm": pixel_size}, issues


def _mask(
    source: Path, target: Path, spec: Spec, shape: tuple | None
) -> tuple[str | None, tuple | None, list[Issue]]:
    """Check one candidate and write its lossless copy; return its hash, shape and issues."""
    check = partial(validate.check_mask, shape=shape, ndim=spec.ndim, n_labels=spec.n_labels)
    mask, issues = _read(source, "mask_unreadable", check)
    if mask is None:
        target.unlink(missing_ok=True)
        return None, shape, issues
    mask = mask.astype(np.uint8, copy=False)  # value-preserving: the labels were just checked
    io.write_mask(target, mask)
    return io.content_hash(mask), mask.shape, issues


def _roi(raw: Path, out: Path, spec: Spec, rows: pd.DataFrame) -> tuple[list, list]:
    """Process one ROI; return its manifest records and issues."""
    roi = rows.roi.iloc[0]
    folder = out / roi
    folder.mkdir(parents=True, exist_ok=True)
    for stale in set(folder.glob("*.tif")) - {folder / f"{c}.tif" for c in rows.candidate}:
        stale.unlink()
    image = rows.image.iloc[0]
    source = None if pd.isna(image) else raw / image
    fields, found = _image(source, folder / "image.npy", spec)
    issues = [issue._replace(roi=roi) for issue in found]
    records, seen, shape = [], set(), fields["shape"]  # without an image, the first mask sets it
    for row in rows.itertuples(index=False):
        target = folder / f"{row.candidate}.tif"
        digest, shape, found = _mask(raw / row.source, target, spec, shape)
        if digest is not None and digest in seen:
            found.append(Issue("warning", "duplicate_candidate"))
        seen.add(digest)
        issues += [issue._replace(roi=roi, candidate=row.candidate) for issue in found]
        records.append({**row._asdict(), **fields, "valid": digest is not None, "hash": digest})
    return records, issues


def run(
    dataset: str, raw: Path, out: Path, manifest: pd.DataFrame, workers: int
) -> tuple[pd.DataFrame, list[Issue]]:
    """Process every ROI of `manifest`; return the manifest with check results, and the issues."""
    work = partial(_roi, raw, out, SPECS[dataset])
    groups = [rows for _, rows in manifest.groupby("roi")]
    with ProcessPoolExecutor(workers) as pool:
        results = list(pool.map(work, groups))
    records = [record for roi_records, _ in results for record in roi_records]
    issues = [issue for _, roi_issues in results for issue in roi_issues]
    table = pd.DataFrame(records)
    table["shape"] = table["shape"].map(lambda s: s and "x".join(map(str, s)))
    return table, issues
