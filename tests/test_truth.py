import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import tifffile
from conftest import run

from segqa import truth


def _volume(*boxes: tuple[int, int]) -> np.ndarray:
    """A 3D mask with one cube per (start, stop) along every axis."""
    mask = np.zeros((20, 20, 20), bool)
    for start, stop in boxes:
        mask[start:stop, start:stop, start:stop] = True
    return mask


def test_dice():
    a, b = _volume((0, 4)), _volume((2, 6))
    assert truth.dice(a, a) == 1
    assert truth.dice(a, b) == 2 * 8 / 128
    assert math.isnan(truth.dice(_volume(), _volume()))
    assert truth.dice(a, _volume()) == 0


def test_class_dice_skips_classes_absent_from_both_and_zeroes_one_sided_ones():
    reference = np.array([[1, 1, 0, 0]])
    assert truth.class_dice(reference, reference) == 1
    assert truth.class_dice(np.array([[1, 1, 3, 0]]), reference) == 0.5
    assert math.isnan(truth.class_dice(np.zeros((1, 4), int), np.zeros((1, 4), int)))


def test_object_f1_counts_objects_not_voxels():
    reference = _volume((0, 4), (10, 14))
    assert truth.object_f1(reference, reference) == 1
    assert truth.object_f1(_volume((0, 4)), reference) == 2 / 3
    assert truth.object_f1(_volume((0, 2), (10, 14)), reference) == 0.5
    assert truth.object_f1(_volume(), reference) == 0
    assert math.isnan(truth.object_f1(_volume(), _volume()))


def _truth(dataset: str, raw: Path, tmp_path: Path) -> Path:
    """Run the command with a truth folder and return the path of the truth file."""
    run(dataset, raw, tmp_path, "--truth", str(tmp_path / "truth"))
    return tmp_path / "truth" / f"{dataset}.csv"


def test_vesicle_truth_covers_only_rois_with_ground_truth(vesicles, tmp_path):
    table = pd.read_csv(_truth("vesicles", vesicles, tmp_path))
    assert set(table.roi) == {"T001"} and len(table) == 3
    assert table.dice.max() == 1 and table.dice.min() < 1


def test_lamella_truth_names_the_proofread_label_and_manifests_do_not(lamellae, tmp_path):
    table = pd.read_csv(_truth("lamellae", lamellae, tmp_path))
    proofread = table[table.origin == "proofread"]
    assert len(proofread) == table.roi.nunique() == 4 and proofread.dice.eq(1).all()
    assert table[table.origin != "proofread"].dice.lt(1).all()
    for file in (tmp_path / "manifests").iterdir():
        text = file.read_text()
        assert "proofread" not in text and "model_" not in text and "dice" not in text


def test_no_truth_file_without_answers(lamellae, tmp_path):
    assert _truth("lamellae", lamellae, tmp_path).exists()
    (lamellae / "key.csv").unlink()
    assert not _truth("lamellae", lamellae, tmp_path).exists()


def test_unreadable_image_and_odd_label_shape_do_not_stop_the_truth_step(lamellae, tmp_path):
    folder = lamellae / "data" / "batch_01" / "adaptive_polish"
    (folder / "sem-A" / "img_0001.tif").write_bytes(b"not a tiff")
    tifffile.imwrite(folder / "sem-C_labels" / "img_0001.tif", np.zeros((5, 5), np.uint8))
    table = pd.read_csv(_truth("lamellae", lamellae, tmp_path))
    assert table[table.roi == "img_0001"].dice.isna().sum() == 1 and len(table) == 16


def test_truth_cannot_be_written_beside_the_manifest(lamellae, tmp_path):
    with pytest.raises(SystemExit):
        run("lamellae", lamellae, tmp_path, "--truth", str(tmp_path / "manifests"))
