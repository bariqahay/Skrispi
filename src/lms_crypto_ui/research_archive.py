"""Verified, read-only access to final D09 display artifacts."""
from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from .data import ROOT

CHARTS = {
    "U01": "U01-correctness.png", "U02": "U02-tamper-detection.png",
    "U03": "U03-avalanche.png", "U04": "U04-entropy.png",
    "U05": "U05-time-payload.png", "U06": "U06-throughput-payload.png",
    "U07": "U07-hmac-overhead-ms.png", "U09": "U09-scalability-records.png",
    "U10": "U10-scalability-payload.png",
}
CSVS = ("security-outcomes.csv", "security-statistics.csv",
        "performance-statistics.csv", "hmac-overhead-statistics.csv", "growth-ratios.csv")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while block := stream.read(1024 * 1024):
            digest.update(block)
    return digest.hexdigest()


class ResearchArchive:
    def __init__(self, root: Path = ROOT):
        self.root = root
        self.base = root / "results/development-09-python"
        manifest = json.loads((self.base / "manifest-sha256.json").read_text(encoding="utf-8"))
        self.expected = manifest["files"]
        for relative, expected in self.expected.items():
            path = (root / relative).resolve()
            if not path.is_relative_to(self.base.resolve()):
                raise ValueError(f"Path manifest D09 di luar arsip: {relative}")
            if sha256(path) != expected:
                raise ValueError(f"Checksum D09 tidak cocok: {relative}")
        self.validation = json.loads(self._verified("analysis-validation.json").read_text(encoding="utf-8"))
        if self.validation.get("status") != "ANALYZED" or self.validation.get("backend") != "PyPy Full Manual / algebraic AES S-Box":
            raise ValueError("Metadata backend/analisis D09 tidak sesuai")
        for stage, key in (("07", "d07_manifest_sha256"), ("08", "d08_manifest_sha256")):
            path = root / f"results/development-{stage}-python/full-20261214-01/final-manifest.json"
            if sha256(path) != self.validation[key]:
                raise ValueError(f"Manifest D{stage} tidak cocok dengan D09")
        self.rows = {}
        for name in CSVS:
            with self._verified(name).open(encoding="utf-8", newline="") as stream:
                self.rows[name] = list(csv.DictReader(stream))
        self.chart_paths = {key: self._verified("charts/" + value) for key, value in CHARTS.items()}

    def _verified(self, relative: str) -> Path:
        key = "results/development-09-python/" + relative
        expected = self.expected.get(key)
        if not expected:
            raise ValueError(f"Artefak tidak ada pada manifest D09: {relative}")
        path = self.root / key
        if sha256(path) != expected:
            raise ValueError(f"Checksum D09 tidak cocok: {relative}")
        return path

    def csv(self, name: str) -> list[dict[str, str]]:
        return self.rows[name]

    def payload_series(self, metric: str) -> list[dict]:
        rows = self.csv("performance-statistics.csv")
        selected = [r for r in rows if r["pass"] == "PRIMARY" and r["mode"] == "WITH_HMAC"
                    and r["axis"] == "PAYLOAD" and r["metric"] == metric
                    and r["component"] in ("ENCRYPT_BATCH", "DECRYPT_BATCH")]
        if len(selected) != 10 or any(r["n"] != "30" for r in selected):
            raise ValueError("Matriks payload PRIMARY HMAC tidak lengkap")
        return [{**r, "mean_value": float(r["mean"]), "sd_value": float(r["sample_sd"])}
                for r in sorted(selected, key=lambda r: (int(r["payload_bytes"]), r["component"]))]
