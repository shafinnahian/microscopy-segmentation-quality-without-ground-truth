import numpy as np
import pytest

from segqa import validate

MASK = np.array([[0, 1], [1, 0]], np.uint8)


def codes(issues):
    return [(issue.level, issue.code) for issue in issues]


def test_good_inputs_raise_no_issue():
    assert validate.check_image(np.ones((2, 2), np.float32), ndim=2) == []
    assert validate.check_mask(MASK, (2, 2), ndim=2, n_labels=2) == []
    assert validate.check_mask(MASK.astype(bool), (2, 2), ndim=2, n_labels=2) == []
    assert validate.check_mask(MASK.astype(float), None, ndim=2, n_labels=2) == []


@pytest.mark.parametrize(
    ("image", "ndim", "expected"),
    [
        (np.ones((2, 2, 3)), 2, ("error", "image_ndim")),
        (np.array([[1.0, np.nan]]), 2, ("error", "image_not_finite")),
        (np.array([[1.0, np.inf]]), 2, ("error", "image_not_finite")),
    ],
)
def test_image_issues(image, ndim, expected):
    assert codes(validate.check_image(image, ndim)) == [expected]


@pytest.mark.parametrize(
    ("mask", "shape", "expected"),
    [
        (np.zeros((3, 2), np.uint8), (2, 2), ("error", "shape_mismatch")),
        (np.zeros((2, 2, 2), np.uint8), None, ("error", "shape_mismatch")),
        (MASK * 2, (2, 2), ("error", "bad_labels")),
        (MASK * 0.5, (2, 2), ("error", "bad_labels")),
        (MASK.astype(np.int8) * -1, (2, 2), ("error", "bad_labels")),
        (np.zeros((2, 2), np.uint8), (2, 2), ("warning", "constant_mask")),
        (np.ones((2, 2), np.uint8), (2, 2), ("warning", "constant_mask")),
    ],
)
def test_mask_issues(mask, shape, expected):
    issues = validate.check_mask(mask, shape, ndim=2, n_labels=2)
    assert codes(issues) == [expected]
    assert validate.has_error(issues) == (expected[0] == "error")
