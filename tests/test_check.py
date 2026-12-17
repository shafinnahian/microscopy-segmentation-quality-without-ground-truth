import json

import numpy as np
import pandas as pd
import tifffile
from conftest import run

from segqa import check


def test_clean_data_gives_a_full_manifest_and_no_issues(vesicles, lamellae, tmp_path):
    manifest, issues = run("vesicles", vesicles, tmp_path)
    assert issues.empty and manifest.valid.all() and manifest.image_ok.all()
    assert set(manifest["shape"]) == {"12x16x16"} and set(manifest.pixel_size_nm) == {1.584}
    assert set(manifest.image_dtype) == {"float32"}
    assert manifest.groupby("roi")["hash"].nunique().eq(3).all()
    manifest, issues = run("lamellae", lamellae, tmp_path)
    assert issues.empty and set(manifest.pixel_size_nm.round(6)) == {25.0}


def test_rerun_follows_the_raw_data_and_writes_nothing_into_it(vesicles, tmp_path):
    def stamps() -> dict:
        return {path: path.stat().st_mtime_ns for path in vesicles.rglob("*")}

    before = stamps()
    first, _ = run("vesicles", vesicles, tmp_path)
    again, _ = run("vesicles", vesicles, tmp_path)
    pd.testing.assert_frame_equal(first, again)
    assert before == stamps()

    changed = sorted((vesicles / "segmentations").glob("T001*"))[0]
    tifffile.imwrite(changed, np.ones((12, 16, 16), np.uint8))
    after, _ = run("vesicles", vesicles, tmp_path)
    assert (first.hash != after.hash).sum() == 1


def test_bad_inputs_are_reported_and_never_dropped(vesicles, tmp_path):
    masks = sorted((vesicles / "segmentations").glob("T001*"))
    tifffile.imwrite(masks[0], tifffile.imread(masks[0]).astype(np.uint16) * 300)
    masks[1].write_bytes(b"not a tiff")
    (vesicles / "image" / "T002.tiff").unlink()
    twin = sorted((vesicles / "segmentations").glob("T002*"))
    tifffile.imwrite(twin[1], tifffile.imread(twin[0]))
    tifffile.imwrite(twin[2], np.zeros((10, 16, 16), np.uint8))
    manifest, issues = run("vesicles", vesicles, tmp_path)

    assert len(manifest) == 6
    found = set(zip(issues.level, issues.code, issues.roi, strict=True))
    assert found == {
        ("warning", "not_binary", "T001"),
        ("error", "mask_unreadable", "T001"),
        ("error", "image_missing", "T002"),
        ("warning", "duplicate_candidate", "T002"),
        ("warning", "constant_mask", "T002"),
    }
    assert manifest.groupby("roi").valid.sum().to_dict() == {"T001": 2, "T002": 3}
    assert not manifest[manifest.roi == "T002"].image_ok.any()


def test_flat_and_non_finite_images(vesicles, tmp_path):
    tifffile.imwrite(vesicles / "image" / "T001.tiff", np.ones((12, 16, 16), np.float32))
    tifffile.imwrite(vesicles / "image" / "T002.tiff", np.full((12, 16, 16), np.nan, np.float32))
    manifest, issues = run("vesicles", vesicles, tmp_path)
    assert dict(zip(issues.roi, issues.code, strict=True)) == {
        "T001": "flat_image",
        "T002": "image_not_finite",
    }
    (lamella := tmp_path / "plain.tif").parent.mkdir(exist_ok=True)
    tifffile.imwrite(lamella, np.zeros((4, 4), np.uint8))
    assert check._image(lamella, check.SPECS["lamellae"])[1][-1].code == "pixel_size_unknown"
    assert manifest.groupby("roi").image_ok.first().to_dict() == {"T001": True, "T002": False}


def test_pixel_size_is_none_when_not_stated_and_nan_when_not_square(tmp_path):
    oblong = json.dumps({"pixel_size": {"x": 1e-9, "y": 2e-9}})
    for name, description, absent in [
        ("a.tif", None, True),
        ("b.tif", "hello", True),
        ("c.tif", oblong, False),
    ]:
        tifffile.imwrite(tmp_path / name, np.zeros((2, 2), np.uint8), description=description)
        size = check.pixel_size_nm(tmp_path / name)
        assert size is None if absent else np.isnan(size)
