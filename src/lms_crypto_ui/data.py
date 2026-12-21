"""Read-only D09 summaries and bounded/streaming OULAD access."""
from __future__ import annotations

import csv
import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
from threading import Event

ROOT = Path(__file__).resolve().parents[2]
RUN_CONFIG = ROOT / "results/development-07-python/full-20261214-01/run-config.json"
D09 = ROOT / "results/development-09-python"


@dataclass(frozen=True)
class DatasetInfo:
    name: str
    path: Path
    records: int
    size: int
    sha256: str
    header: tuple[str, ...]


def _hash_file(path: Path, cancel: Event | None = None, progress=None) -> str:
    digest = hashlib.sha256()
    done = 0
    with path.open("rb") as stream:
        while block := stream.read(1024 * 1024):
            if cancel is not None and cancel.is_set():
                raise InterruptedError("Pemeriksaan dibatalkan")
            digest.update(block)
            done += len(block)
            if progress is not None:
                progress(done, path.stat().st_size)
    return digest.hexdigest()


class ResearchResults:
    """Trusted display values from D09, never recomputes experiment metrics."""

    def __init__(self, root: Path = ROOT):
        self.root = root

    def _verified(self, relative: str) -> Path:
        manifest = json.loads((self.root / "results/development-09-python/manifest-sha256.json").read_text(encoding="utf-8"))
        key = "results/development-09-python/" + relative
        expected = manifest["files"].get(key)
        if not expected:
            raise ValueError(f"Berkas tidak tercatat pada manifest D09: {relative}")
        path = self.root / key
        if _hash_file(path) != expected:
            raise ValueError(f"Checksum D09 tidak cocok: {relative}")
        return path

    def summary(self) -> dict:
        validation = json.loads(self._verified("analysis-validation.json").read_text(encoding="utf-8"))
        with self._verified("security-outcomes.csv").open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        with self._verified("performance-statistics.csv").open(encoding="utf-8", newline="") as stream:
            scenarios = {r["scenario_id"] for r in csv.DictReader(stream) if r["pass"] == "PRIMARY"}
        d07_config = json.loads((self.root / "results/development-07-python/full-20261214-01/run-config.json").read_text(encoding="utf-8"))
        correct = sum(int(r["successes"]) for r in rows if r["metric"] == "CORRECTNESS")
        tamper = sum(int(r["successes"]) for r in rows if r["metric"] == "TAMPER")
        return {"correctness": correct, "tamper": tamper, "tables": len(validation["d07_dataset"]),
                "security_sessions": int(d07_config["scenario_count"]), "performance_scenarios": len(scenarios),
                "backend": validation["backend"]}


class DatasetRepository:
    def __init__(self, root: Path = ROOT, directory: Path | None = None):
        self.root = root
        config = json.loads((root / "results/development-07-python/full-20261214-01/run-config.json").read_text(encoding="utf-8"))
        candidates = [directory, Path(os.environ["LMS_OULAD_DIR"]) if os.environ.get("LMS_OULAD_DIR") else None,
                      root / "data", Path(config["dataset_dir"])]
        self.directory = next((p for p in candidates if p is not None and p.is_dir()), Path(config["dataset_dir"]))
        self.info = {row["table"]: DatasetInfo(row["table"], self.directory / row["table"],
                     int(row["records"]), int(row["bytes"]), row["sha256"], tuple(row["header"]))
                     for row in config["dataset"]}

    def preview(self, name: str, limit: int, cancel: Event | None = None) -> tuple[list[str], list[list[str]]]:
        if limit not in (25, 50, 100):
            raise ValueError("Jumlah preview harus 25, 50, atau 100")
        meta = self.info[name]
        with meta.path.open("r", encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream, strict=True)
            header = next(reader, None)
            if header != list(meta.header):
                raise ValueError(f"Header CSV tidak cocok: {name}")
            values = []
            for row in reader:
                if cancel is not None and cancel.is_set():
                    raise InterruptedError("Preview dibatalkan")
                if len(row) != len(header):
                    raise ValueError(f"Jumlah kolom CSV tidak sesuai pada record {len(values)+1}: {name}")
                values.append(row)
                if len(values) >= limit:
                    break
        return header, values

    def integrity(self, name: str, cancel: Event | None = None, progress=None) -> dict:
        meta = self.info[name]
        actual_size = meta.path.stat().st_size
        actual_hash = _hash_file(meta.path, cancel, progress)
        return {"size": actual_size, "sha256": actual_hash,
                "size_match": actual_size == meta.size, "hash_match": actual_hash == meta.sha256}
