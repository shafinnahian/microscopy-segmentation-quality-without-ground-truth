import math

import numpy as np
import pytest

from segqa.edge import edge_contrast


def _scene(shape: tuple[int, ...] = (6, 40, 40), noise: float = 0.2) -> tuple:
    """A noisy bright volume holding one dark box, and the mask of that box."""
    truth = np.zeros(shape, bool)
    truth[..., 10:30, 12:28] = True
    image = np.random.default_rng(0).normal(1.0, noise, shape).astype(np.float32)
    image[truth] -= 1
    return image, truth


def test_true_boundary_beats_shifted_grown_and_shrunk_ones():
    image, truth = _scene()
    best = edge_contrast(image, truth)
    grown, shrunk = np.zeros_like(truth), np.zeros_like(truth)
    grown[..., 7:33, 9:31] = True
    shrunk[..., 13:27, 15:25] = True
    for worse in (np.roll(truth, 3, axis=-1), grown, shrunk):
        assert best > 2 * abs(edge_contrast(image, worse))


def test_same_answer_in_2d_and_for_any_brightness_scale_or_integer_type():
    image, truth = _scene()
    expected = edge_contrast(image, truth)
    assert edge_contrast(image * 300 + 5000, truth) == pytest.approx(expected, rel=1e-4)
    stored = np.round(image * 100 + 100).astype(np.uint16)
    assert edge_contrast(stored, truth) == pytest.approx(expected, rel=0.02)
    assert edge_contrast(image.astype(np.float64) + 1e9, truth) == pytest.approx(expected, rel=1e-4)
    assert edge_contrast(image[0], truth[0]) == edge_contrast(image[:1], truth[:1])
    assert edge_contrast(image, truth.astype(np.uint8) * 3) == expected


def test_sign_follows_polarity_and_noise_alone_scores_near_zero():
    image, truth = _scene()
    assert edge_contrast(-image, truth) == pytest.approx(-edge_contrast(image, truth), rel=1e-5)
    rng = np.random.default_rng(1)
    noise = rng.normal(size=(8, 64, 64)).astype(np.float32)
    assert abs(edge_contrast(noise, rng.random(noise.shape) < 0.3)) < 0.02


def test_thin_and_single_voxel_masks_and_volume_borders_are_measured():
    image = np.ones((1, 9, 9), np.float32)
    image[0, 4, 4] = 0
    dot = image == 0
    assert edge_contrast(image, dot) > 0
    edge = np.zeros_like(dot)
    edge[0, :, 0] = True  # touches three borders; only its inner side is a boundary
    image[0, :, 0] = 0
    assert edge_contrast(image, edge) > 0


def test_nan_when_there_is_nothing_to_measure():
    image, truth = _scene()
    flat = np.ones_like(image)
    slab = np.zeros_like(truth)
    slab[2:4] = True  # boundary only along depth, which is not measured
    for picture, mask in [
        (image, np.zeros_like(truth)),
        (image, np.ones_like(truth)),
        (image, slab),
        (flat, truth),
        (np.where(truth, np.nan, image), truth),
        (np.where(truth, np.inf, image), truth),
    ]:
        assert math.isnan(edge_contrast(picture, mask))
    for picture, mask in [(image, truth[1:]), (image[0, 0], truth[0, 0])]:
        with pytest.raises(ValueError, match="one shape, 2D or more"):
            edge_contrast(picture, mask)
