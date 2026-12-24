"""Archiving convention helpers for Temporal Dark Forest runs.

Convention (see REPRODUCING.md): every experiment run writes, into its
``runs/<name>/`` output folder,

1. ``config.json`` -- provenance record with the generating script, its
   parameters, the seed ranges it used, a git-agnostic version marker
   (the ``version:`` field of CITATION.cff, so it works in a plain tarball
   with no .git directory), a UTC timestamp, and the Python version.
2. ``pair_deltas.csv`` -- one row per paired comparison (seed, cell
   identifiers, sync value, async value, delta) wherever the script
   computes paired sync/async differences, so means/CIs/p-values in the
   aggregate outputs can be recomputed from archived data alone.
3. The script's existing aggregate outputs (``summary.json``, result
   CSVs, figures) unchanged.

Note: ``config.json`` contains a timestamp and ``summary.json`` files
contain ``elapsed_sec``, so neither is byte-identical across reruns by
design. The scientific outputs (result CSVs, pair_deltas.csv) are.
"""

from __future__ import annotations

import csv
import json
import platform
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, Mapping, Optional, Sequence

ARCHIVE_FORMAT_VERSION = 1


def version_marker(root: Optional[Path] = None) -> str:
    """Git-agnostic version marker: ``version:`` from CITATION.cff.

    Falls back to ``"unknown"`` if CITATION.cff is missing or has no
    version field. Never shells out to git.
    """
    base = root if root is not None else Path(__file__).resolve().parent
    cff = base / "CITATION.cff"
    try:
        text = cff.read_text(encoding="utf-8")
    except OSError:
        return "unknown"
    m = re.search(r'^version:\s*"?([^"\n]+)"?\s*$', text, re.MULTILINE)
    return m.group(1).strip() if m else "unknown"


def _jsonable(value):
    if isinstance(value, Mapping):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, Path):
        return str(value)
    return value


def write_config(
    out_dir: Path,
    script: str,
    params: Optional[Mapping[str, object]] = None,
    seed_ranges: Optional[Mapping[str, Sequence[int]]] = None,
    outputs: Optional[Sequence[str]] = None,
    inputs: Optional[Sequence[str]] = None,
) -> Path:
    """Write ``config.json`` provenance record into ``out_dir``.

    ``seed_ranges`` maps a label to an inclusive ``[first, last]`` seed
    pair, e.g. ``{"holdout": [10000, 10499]}``.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    config: Dict[str, object] = {
        "archive_format_version": ARCHIVE_FORMAT_VERSION,
        "script": script,
        "version": version_marker(),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "python_version": platform.python_version(),
        "params": _jsonable(dict(params or {})),
        "seed_ranges": _jsonable(dict(seed_ranges or {})),
    }
    if inputs is not None:
        config["inputs"] = list(inputs)
    if outputs is not None:
        config["outputs"] = list(outputs)
    path = out_dir / "config.json"
    path.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    return path


def write_pair_deltas(
    out_dir: Path,
    rows: Iterable[Mapping[str, object]],
    filename: str = "pair_deltas.csv",
    fieldnames: Optional[Sequence[str]] = None,
) -> Path:
    """Write one row per paired comparison to ``out_dir/filename``.

    Rows should carry at least: cell identifiers (e.g. delay and the
    swept parameter), ``seed``, ``mc_sync``, ``mc_async`` and ``delta``
    (= async - sync), so aggregate statistics can be recomputed.
    Floats are written at full ``repr`` precision to avoid rounding
    drift when recomputing.
    """
    rows = list(rows)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if fieldnames is None:
        if not rows:
            raise ValueError("write_pair_deltas: no rows and no fieldnames given")
        fieldnames = list(rows[0].keys())
    path = out_dir / filename
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(fieldnames))
        w.writeheader()
        for r in rows:
            w.writerow({k: (repr(r[k]) if isinstance(r.get(k), float) else r.get(k))
                        for k in fieldnames})
    return path
