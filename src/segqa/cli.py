"""Command line entry point: `segqa <dataset> --raw <folder> --manifests <folder>`."""

import argparse
from pathlib import Path

import pandas as pd

from segqa import inventory
from segqa.validate import Issue


def main(argv: list[str] | None = None) -> None:
    """Prepare one dataset and write its manifest and the issues found."""
    parser = argparse.ArgumentParser(prog="segqa", description=main.__doc__)
    parser.add_argument("dataset", choices=sorted(inventory.BUILDERS))
    parser.add_argument("--raw", type=Path, required=True, help="folder holding the raw dataset")
    parser.add_argument("--manifests", type=Path, required=True, help="folder for the manifest")
    args = parser.parse_args(argv)

    manifest, issues = inventory.build(args.dataset, args.raw)
    args.manifests.mkdir(parents=True, exist_ok=True)
    manifest.to_csv(args.manifests / f"{args.dataset}.csv", index=False)
    issue_table = pd.DataFrame(issues, columns=Issue._fields)
    issue_table.to_csv(args.manifests / f"{args.dataset}_issues.csv", index=False)
    rois = manifest.roi.nunique()
    print(f"{args.dataset}: {len(manifest)} candidates in {rois} ROIs, {len(issues)} issues")
