import pandas as pd
import pytest

from segqa import cli, inventory


def test_vesicles_manifest(vesicles):
    manifest, issues = inventory.build("vesicles", vesicles)
    assert list(manifest.columns) == inventory.COLUMNS
    assert manifest.groupby("roi").size().to_dict() == {"T001": 3, "T002": 3}
    assert manifest.image.notna().all()
    assert not issues


def test_ids_are_stable_and_neutral(vesicles):
    first, _ = inventory.build("vesicles", vesicles)
    second, _ = inventory.build("vesicles", vesicles)
    pd.testing.assert_frame_equal(first, second)
    assert first.candidate.str.fullmatch(r"c[0-9a-f]{10}").all()


def test_vesicles_report_orphan_images_and_lone_candidates(vesicles):
    (vesicles / "segmentations" / "T002_pred_001.tif").unlink()
    (vesicles / "segmentations" / "T002_pred_002.tif").unlink()
    (vesicles / "image" / "T002.tiff").rename(vesicles / "image" / "T003.tiff")
    manifest, issues = inventory.build("vesicles", vesicles)
    assert manifest[manifest.roi == "T002"].image.isna().all()
    assert {(i.code, i.roi) for i in issues} == {
        ("no_candidates", "T003"),
        ("few_candidates", "T002"),
    }


def test_lamellae_manifest(lamellae):
    manifest, _ = inventory.build("lamellae", lamellae)
    assert (manifest.groupby("roi").size() == 4).all()
    assert manifest.groupby("roi").image.nunique().eq(1).all()
    assert manifest.groupby("group").split.nunique().eq(1).all()
    assert set(manifest[manifest.split == "locked_test"].group) == {inventory.LOCKED_TEST_GROUP}


def test_lamellae_warn_when_the_locked_test_batch_is_absent(lamellae):
    labels = pd.read_csv(lamellae / "labels.csv")
    labels[labels.image.str.contains("batch_02")].to_csv(lamellae / "labels.csv", index=False)
    manifest, issues = inventory.build("lamellae", lamellae)
    assert (manifest.split == "dev").all()
    assert [issue.code for issue in issues] == ["no_locked_test_group"]


def test_lamellae_reject_an_image_listed_under_two_batches(lamellae):
    labels = pd.read_csv(lamellae / "labels.csv")
    labels.loc[0, "image"] = labels.loc[0, "image"].replace("batch_01", "batch_02")
    labels.to_csv(lamellae / "labels.csv", index=False)
    with pytest.raises(ValueError, match="exactly one batch"):
        inventory.build("lamellae", lamellae)


def test_lamellae_reject_duplicate_rows(lamellae):
    labels = pd.read_csv(lamellae / "labels.csv")
    pd.concat([labels, labels.head(1)]).to_csv(lamellae / "labels.csv", index=False)
    with pytest.raises(ValueError, match="more than once"):
        inventory.build("lamellae", lamellae)


def test_lamellae_reject_empty_cells(lamellae):
    labels = pd.read_csv(lamellae / "labels.csv")
    labels.loc[0, "label"] = None
    labels.to_csv(lamellae / "labels.csv", index=False)
    with pytest.raises(ValueError, match="empty cells"):
        inventory.build("lamellae", lamellae)


def test_wrong_raw_folder_is_an_error(tmp_path):
    with pytest.raises(ValueError, match="no vesicles candidates"):
        inventory.build("vesicles", tmp_path)


def test_cli_writes_manifest_and_issues(vesicles, tmp_path):
    (vesicles / "segmentations" / "T002_pred_001.tif").unlink()
    (vesicles / "segmentations" / "T002_pred_002.tif").unlink()
    cli.main(["vesicles", "--raw", str(vesicles), "--manifests", str(tmp_path / "m")])
    assert len(pd.read_csv(tmp_path / "m" / "vesicles.csv")) == 4
    assert pd.read_csv(tmp_path / "m" / "vesicles_issues.csv").code.tolist() == ["few_candidates"]
