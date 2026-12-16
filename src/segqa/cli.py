"""Command line entry point: `segqa <dataset> --raw ... --processed ... --manifests ...`."""

import argparse
from pathlib import Path

import pandas as pd

from segqa import inventory, process
from segqa.validate import Issue


def main(argv: list[str] | None = None) -> None:
    """Check one raw dataset, write its processed copy, its manifest and the issues found."""
    parser = argparse.ArgumentParser(prog="segqa", description=main.__doc__)
    parser.add_argument("dataset", choices=sorted(inventory.BUILDERS))
    parser.add_argument("--raw", type=Path, required=True, help="folder holding the raw dataset")
    parser.add_argument("--processed", type=Path, required=True, help="folder for processed data")
    parser.add_argument("--manifests", type=Path, required=True, help="folder for the manifest")
    parser.add_argument("--workers", type=int, default=4, help="ROIs processed in parallel")
    args = parser.parse_args(argv)

    manifest, issues = inventory.build(args.dataset, args.raw)
    manifest, found = process.run(args.dataset, args.raw, args.processed, manifest, args.workers)
    issues += found
    args.manifests.mkdir(parents=True, exist_ok=True)
    manifest.to_csv(args.manifests / f"{args.dataset}.csv", index=False)
    issue_table = pd.DataFrame(issues, columns=Issue._fields)
    issue_table.to_csv(args.manifests / f"{args.dataset}_issues.csv", index=False)
    errors = int((issue_table.level == "error").sum())
    print(
        f"{args.dataset}: {len(manifest)} candidates in {manifest.roi.nunique()} ROIs, "
        f"{errors} errors, {len(issues) - errors} warnings"
    )
