"""Issues found while preparing a dataset. Nothing here repairs data."""

from typing import NamedTuple


class Issue(NamedTuple):
    """One finding: an `error` makes an image or candidate unusable, a `warning` does not."""

    level: str
    code: str
    detail: str = ""
    roi: str = ""
    candidate: str = ""
