"""CPython GUI bridge to the isolated PyPy manual-cryptography process."""
from __future__ import annotations

import json
import os
import subprocess
import threading
from pathlib import Path


class CryptoProcess:
    def __init__(self, project_root: Path | None = None, executable: Path | None = None):
        self.root = project_root or Path(__file__).resolve().parents[2]
        self.config = self.root / "results/development-07-python/full-20261214-01/run-config.json"
        self.executable = executable
        self.process = None
        self._serial = threading.Lock()
        self._cancelled = False

    def _start(self):
        if self._cancelled:
            raise RuntimeError("Sesi dibatalkan")
        if self.process is not None and self.process.poll() is None:
            return
        if not self.config.is_file():
            raise RuntimeError("Konfigurasi baseline D07 tidak tersedia")
        reference = json.loads(self.config.read_text(encoding="utf-8"))
        executable = Path(self.executable or os.environ.get("LMS_CRYPTO_PYPY") or reference["runtime"]["executable"])
        if not executable.is_file():
            raise RuntimeError("Runtime PyPy tidak tersedia")
        environment = os.environ.copy()
        environment["PYTHONPATH"] = str(self.root / "src")
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self.process = subprocess.Popen(
            [str(executable), "-u", "-m", "lms_crypto_ui.crypto_worker", str(self.config)],
            cwd=self.root, env=environment, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, encoding="utf-8", bufsize=1,
            creationflags=flags)

    def request(self, payload: dict) -> dict:
        with self._serial:
            self._start()
            process = self.process
            try:
                process.stdin.write(json.dumps(payload, separators=(",", ":")) + "\n")
                process.stdin.flush()
                line = process.stdout.readline()
            except (OSError, ValueError) as exc:
                raise RuntimeError("Worker kriptografi terhenti") from exc
            if not line:
                raise RuntimeError("Worker kriptografi terhenti atau backend tidak valid")
            reply = json.loads(line)
            if not reply.get("ok"):
                raise ValueError(reply.get("error", "Operasi gagal"))
            return reply

    def close(self):
        self._cancelled = True
        process = self.process
        self.process = None
        if process is not None:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=3)
            for pipe in (process.stdin, process.stdout):
                if pipe:
                    pipe.close()
