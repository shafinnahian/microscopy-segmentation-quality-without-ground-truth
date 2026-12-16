import json

import numpy as np
import pandas as pd
import pytest
import tifffile

from segqa import cli, io


def run(dataset, raw, tmp_path, *extra):
    """Run the command and return the manifest and the issue table."""
    out, manifests = tmp_path / "processed", tmp_path / "manifests"
    arguments = ["--raw", str(raw), "--processed", str(out), "--manifests", str(manifests)]
    cli.main([dataset, *arguments, "--workers", "1", *extra])
    table = pd.read_csv(manifests / f"{dataset}.csv")
    return table, pd.read_csv(manifests / f"{dataset}_issues.csv"), out


def test_candidates_are_copied_losslessly_under_neutral_names(vesicles, tmp_path):
    manifest, issues, out = run("vesicles", vesicles, tmp_path)
    assert issues.empty and manifest.valid.all() and manifest.image_ok.all()
    assert set(manifest["shape"]) == {"12x16x16"} and set(manifest.pixel_size_nm) == {1.584}
    for row in manifest.itertuples():
        copy = io.read_array(out / row.roi / f"{row.candidate}.tif")
        assert np.array_equal(copy, io.read_array(vesicles / row.source))
    assert manifest.groupby("roi")["hash"].nunique().eq(3).all()


def test_lamella_image_is_stored_once_and_normalised(lamellae, tmp_path):
    manifest, _, out = run("lamellae", lamellae, tmp_path)
    assert set(manifest.pixel_size_nm.round(6)) == {25.0}
    image = np.load(out / "img_0001" / "image.npy")
    assert image.dtype == np.float32 and image.shape == (8, 12)
    assert np.percentile(image, 1) == pytest.approx(0, abs=1e-6)
    assert np.percentile(image, 99) == pytest.approx(1, abs=1e-6)
    assert len(list((out / "img_0001").iterdir())) == 5


def test_rerun_follows_the_raw_data(vesicles, tmp_path):
    first, _, out = run("vesicles", vesicles, tmp_path)
    again, _, _ = run("vesicles", vesicles, tmp_path)
    pd.testing.assert_frame_equal(first, again)

    changed, broken = sorted((vesicles / "segmentations").glob("T001*"))[:2]
    tifffile.imwrite(changed, np.ones((12, 16, 16), np.uint8))
    broken.write_bytes(b"not a tiff")
    (vesicles / "image" / "T002.tiff").unlink()
    manifest, _, _ = run("vesicles", vesicles, tmp_path)
    for row in manifest.itertuples():
        copy = out / row.roi / f"{row.candidate}.tif"
        assert copy.exists() == row.valid
        assert not row.valid or np.array_equal(
            io.read_array(copy), io.read_array(vesicles / row.source)
        )
    assert not (out / "T002" / "image.npy").exists()


def test_bad_inputs_are_reported_and_never_dropped(vesicles, tmp_path):
    masks = sorted((vesicles / "segmentations").glob("T001*"))
    tifffile.imwrite(masks[0], np.full((12, 16, 16), 7, np.uint8))
    masks[1].write_bytes(b"not a tiff")
    (vesicles / "image" / "T002.tiff").unlink()
    twin = sorted((vesicles / "segmentations").glob("T002*"))
    tifffile.imwrite(twin[1], io.read_array(twin[0]))
    manifest, issues, out = run("vesicles", vesicles, tmp_path)

    assert len(manifest) == 6
    found = set(zip(issues.level, issues.code, issues.roi, strict=True))
    assert found == {
        ("error", "bad_labels", "T001"),
        ("error", "mask_unreadable", "T001"),
        ("error", "image_missing", "T002"),
        ("warning", "duplicate_candidate", "T002"),
    }
    assert manifest.groupby("roi").valid.sum().to_dict() == {"T001": 1, "T002": 3}
    assert not manifest[manifest.roi == "T002"].image_ok.any()
    assert len(list((out / "T001").glob("c*.tif"))) == 1


def test_sparse_image_keeps_its_signal():
    image = np.zeros((10, 100), np.float32)
    image[0, 0] = 4
    assert io.normalise(image)[0].max() == 1


def test_flat_and_non_finite_images(vesicles, tmp_path):
    tifffile.imwrite(vesicles / "image" / "T001.tiff", np.ones((12, 16, 16), np.float32))
    tifffile.imwrite(vesicles / "image" / "T002.tiff", np.full((12, 16, 16), np.nan, np.float32))
    manifest, issues, out = run("vesicles", vesicles, tmp_path)
    assert dict(zip(issues.roi, issues.code, strict=True)) == {
        "T001": "flat_image",
        "T002": "image_not_finite",
    }
    assert not np.load(out / "T001" / "image.npy").any()
    assert not (out / "T002" / "image.npy").exists()


def test_pixel_size_is_none_when_not_stated_and_nan_when_not_square(tmp_path):
    oblong = json.dumps({"pixel_size": {"x": 1e-9, "y": 2e-9}})
    for name, description, absent in [
        ("a.tif", None, True),
        ("b.tif", "hello", True),
        ("c.tif", oblong, False),
    ]:
        tifffile.imwrite(tmp_path / name, np.zeros((2, 2), np.uint8), description=description)
        size = io.pixel_size_nm(tmp_path / name)
        assert size is None if absent else np.isnan(size)
