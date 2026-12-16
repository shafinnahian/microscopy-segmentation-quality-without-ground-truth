"""Tiny synthetic datasets in the same layout as the real ones."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import tifffile

from segqa import cli


def run(dataset: str, raw: Path, tmp_path: Path, *extra: str) -> tuple:
    """Run the command; return the manifest, the issue table and the processed folder."""
    out, manifests = tmp_path / "processed", tmp_path / "manifests"
    arguments = ["--raw", str(raw), "--processed", str(out), "--manifests", str(manifests)]
    cli.main([dataset, *arguments, "--workers", "1", *extra])
    table = pd.read_csv(manifests / f"{dataset}.csv")
    return table, pd.read_csv(manifests / f"{dataset}_issues.csv"), out


@pytest.fixture
def vesicles(tmp_path: Path) -> Path:
    """Two tomograms with three candidates each; only T001 has ground truth."""
    raw = tmp_path / "vesicles"
    for sub in ("image", "segmentations", "sample_groundtruth"):
        (raw / sub).mkdir(parents=True)
    truth = np.zeros((12, 16, 16), np.uint8)
    truth[2:6, 2:8, 2:8] = 1
    truth[8:11, 10:14, 10:14] = 1
    rng = np.random.default_rng(0)
    for roi in ("T001", "T002"):
        tifffile.imwrite(raw / "image" / f"{roi}.tiff", rng.random(truth.shape, dtype=np.float32))
        for n in range(3):
            mask = np.roll(truth, n, axis=1)
            tifffile.imwrite(raw / "segmentations" / f"{roi}_pred_{n:03d}.tif", mask)
    tifffile.imwrite(raw / "sample_groundtruth" / "T001_gt.tiff", truth)
    return raw


@pytest.fixture
def lamellae(tmp_path: Path) -> Path:
    """Two lamellae with two images each and four labels per image; slot B is proofread."""
    raw = tmp_path / "lamellae"
    description = json.dumps({"pixel_size": {"x": 2.5e-08, "y": 2.5e-08}})
    proofread = np.zeros((8, 12), np.uint8)
    proofread[2:6, 3:9] = 2
    proofread[0, :] = 4
    rng = np.random.default_rng(0)
    labels, key = [], []
    for i, batch in enumerate(("batch_01", "batch_01", "batch_02", "batch_02"), start=1):
        image_id = f"img_{i:04d}"
        image = rng.integers(0, 255, proofread.shape, dtype=np.uint8)
        key.append(
            {"image_id": image_id, "A": "model_1", "B": "proofread", "C": "model_2", "D": "model_3"}
        )
        for shift, slot in enumerate("BACD"):
            folder = Path("data") / batch / "adaptive_polish"
            image_path = folder / f"sem-{slot}" / f"{image_id}.tif"
            label_path = folder / f"sem-{slot}_labels" / f"{image_id}.tif"
            for path in (image_path, label_path):
                (raw / path).parent.mkdir(parents=True, exist_ok=True)
            tifffile.imwrite(raw / image_path, image, description=description)
            tifffile.imwrite(raw / label_path, np.roll(proofread, shift, axis=1))
            labels.append(
                {
                    "image_id": image_id,
                    "slot": slot,
                    "image": image_path.as_posix(),
                    "label": label_path.as_posix(),
                }
            )
    pd.DataFrame(labels).to_csv(raw / "labels.csv", index=False)
    pd.DataFrame(key).to_csv(raw / "key.csv", index=False)
    return raw
