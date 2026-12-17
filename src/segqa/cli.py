"""Command line entry point: `segqa <dataset> --raw ... --manifests ...`."""

import argparse
from pathlib import Path

import pandas as pd

from segqa import check, inventory, truth
from segqa.validate import Issue


def main(argv: list[str] | None = None) -> None:
    """Check one raw dataset and write its manifest and the issues found."""
    parser = argparse.ArgumentParser(prog="segqa", description=main.__doc__)
    parser.add_argument("dataset", choices=sorted(inventory.BUILDERS))
    parser.add_argument("--raw", type=Path, required=True, help="folder holding the raw dataset")
    parser.add_argument("--manifests", type=Path, required=True, help="folder for the manifest")
    parser.add_argument("--truth", type=Path, help="folder for true scores, kept out of git")
    parser.add_argument("--workers", type=int, default=4, help="ROIs checked in parallel")
    args = parser.parse_args(argv)
    places = args.truth and (args.truth.resolve(), args.manifests.resolve())
    if places and (places[0].is_relative_to(places[1]) or places[1].is_relative_to(places[0])):
        parser.error("--truth and --manifests must be separate folders")

    manifest, issues = inventory.build(args.dataset, args.raw)
    manifest, found = check.run(args.dataset, args.raw, manifest, args.workers)
    issues += found
    args.manifests.mkdir(parents=True, exist_ok=True)
    manifest.to_csv(args.manifests / f"{args.dataset}.csv", index=False)
    issue_table = pd.DataFrame(issues, columns=Issue._fields)
    issue_table.to_csv(args.manifests / f"{args.dataset}_issues.csv", index=False)
    if args.truth:
        args.truth.mkdir(parents=True, exist_ok=True)
        answers = truth.build(args.dataset, args.raw, manifest)
        (args.truth / f"{args.dataset}.csv").unlink(missing_ok=True)
        if not answers.empty:
            answers.to_csv(args.truth / f"{args.dataset}.csv", index=False)
    errors = int((issue_table.level == "error").sum())
    print(
        f"{args.dataset}: {len(manifest)} candidates in {manifest.roi.nunique()} ROIs, "
        f"{errors} errors, {len(issues) - errors} warnings"
    )
    sizes = manifest.groupby("roi").size()
    usual = sizes.mode()[0]
    odd = "".join(f"; {roi} has {n}" for roi, n in sizes[sizes != usual].items())
    print(f"  {usual} candidates per ROI{odd}")
