"""Reading raw files and writing processed ones. Outputs are written atomically."""

import hashlib
import json
import math
import os
from pathlib import Path

import numpy as np
import tifffile


def read_array(path: Path) -> np.ndarray:
    """Read a TIFF as an array without singleton axes."""
    return np.squeeze(tifffile.imread(path))


def pixel_size_nm(path: Path) -> float | None:
    """Pixel size from a JSON image description; None when not stated, NaN when not square."""
    with tifffile.TiffFile(path) as tif:
        description = tif.pages[0].description
    try:
        size = json.loads(description)["pixel_size"]
        x, y = float(size["x"]), float(size["y"])
    except (ValueError, KeyError, TypeError):
        return None
    return x * 1e9 if math.isclose(x, y) else float("nan")


def content_hash(array: np.ndarray) -> str:
    """Short hash of an array's dtype, shape and values."""
    digest = hashlib.sha256(f"{array.dtype}{array.shape}".encode())
    digest.update(np.ascontiguousarray(array))
    return digest.hexdigest()[:16]


def normalise(image: np.ndarray) -> tuple[np.ndarray, float, float]:
    """Map the 1st and 99th percentiles to 0 and 1 without clipping; a flat image gives zeros."""
    low, high = (float(v) for v in np.percentile(image, (1, 99)))
    if high == low:  # nearly all pixels share one value, so the percentiles cannot set a scale
        low, high = float(image.min()), float(image.max())
    if high == low:
        return np.zeros(image.shape, np.float32), low, high
    out = image.astype(np.float32)
    out -= low
    out /= high - low
    return out, low, high


def _temporary(path: Path) -> Path:
    """Where an output is written before it is moved into place, so none is seen half-written."""
    return path.with_name("tmp_" + path.name)


def write_mask(path: Path, mask: np.ndarray) -> None:
    """Write a mask as a compressed TIFF, and refuse to keep a copy that does not read back."""
    tifffile.imwrite(_temporary(path), mask, compression="zlib")
    if not np.array_equal(read_array(_temporary(path)), mask):
        _temporary(path).unlink()
        raise RuntimeError(f"{path} would not be a lossless copy")
    os.replace(_temporary(path), path)


def write_image(path: Path, image: np.ndarray) -> None:
    """Write an image as `.npy`."""
    np.save(_temporary(path), image)
    os.replace(_temporary(path), path)
