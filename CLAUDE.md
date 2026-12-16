# Coding rules for this repo

- Do not add a dependency without asking. The runtime list in `pyproject.toml` is the whole list.
- Do not add a function, option, file or abstraction that nothing uses yet.
- Anything two datasets need lives in one shared function; never copy code between datasets.
- Never modify a candidate mask: no cleaning, hole filling, smoothing or resampling. Defects are the signal.
- Truth (which mask is ground truth or proofread, `key.csv`, Dice tables) is written only under `data/truth/`. A manifest lists every candidate but never says which one is right.
- The slot letter and prediction number in `source` paths must never be used as a feature.
- Every command takes its paths as arguments; no hard-coded locations.
- Public functions get type hints and a one-line docstring. No comment that restates the code.
- Tests use synthetic data only. No real data in git.
- Before a commit: `uv run ruff check .`, `uv run ruff format --check .` and `uv run pytest` must pass.
