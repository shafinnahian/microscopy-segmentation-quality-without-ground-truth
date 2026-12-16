"""An image-based check of a mask: does its boundary sit on a step in image intensity?

Every pair of in-plane neighbours with one voxel inside the mask and one outside is a boundary
face. The score is the mean intensity step over those faces, outside minus inside, divided by the
root-mean-square step between all in-plane neighbours of the image.

- Steps are signed, so noise averages out instead of adding up.
- Rescaling the image does not change the score, so raw and normalised images give the same one.
- Only the last two axes are used: along the depth of a tomogram the missing wedge blurs every
  boundary. A 2D image is measured the same way as one slice of a volume.
- Any non-zero label counts as inside, so a face between two different labels is not a boundary.
- Positive means the labelled structure is darker than its surroundings.
- The divisor includes real structure, so compare scores only between masks of the same image.
- A mask with few faces gives a noisy score: its standard error is roughly 1 / sqrt(faces).
"""

import numpy as np


def edge_contrast(image: np.ndarray, mask: np.ndarray) -> float:
    """Score how well the mask boundary follows intensity steps; NaN when it cannot be measured."""
    if image.shape != mask.shape or image.ndim < 2:
        raise ValueError(
            f"need an image and a mask of one shape, 2D or more: {image.shape}, {mask.shape}"
        )
    if image.dtype.kind != "f":
        image = image.astype(np.float64)  # unsigned integers would wrap when subtracted
    if not np.isfinite(image).all():
        return float("nan")
    inside = (mask != 0).astype(np.int8)
    total = squares = 0.0
    faces = pairs = 0
    for axis in (-2, -1):
        step = np.diff(image, axis=axis)
        leaving = -np.diff(inside, axis=axis)  # +1 stepping out of the mask, -1 stepping in
        total += float(np.sum(step * leaving, dtype=np.float64))
        faces += int(np.count_nonzero(leaving))
        squares += float(np.sum(np.square(step, dtype=np.float64)))
        pairs += step.size
    typical = (squares / pairs) ** 0.5 if pairs else 0.0
    return total / faces / typical if faces and typical else float("nan")
