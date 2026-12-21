"""Application actions and asynchronous dataset work."""
from __future__ import annotations

from .data import DatasetRepository, ResearchResults
from .workers import DatasetWorker
from .crypto_controller import CryptoController


class MainController:
    def __init__(self, window, repository: DatasetRepository | None = None, results: ResearchResults | None = None):
        self.window = window
        self.crypto = CryptoController(window.crypto)
        self.repository = repository or DatasetRepository()
        self.results = results or ResearchResults()
        self.name = "studentInfo.csv"
        self.request_id = 0
        self.workers = []
        self.active = None
        self.integrity_cache = {}
        page = self.window.dataset
        for name, item in page.dataset_buttons.items():
            item.clicked.connect(lambda _checked=False, selected=name: self.select(selected))
        page.limit.currentTextChanged.connect(lambda _text: self.load_preview())
        page.reload_button.clicked.connect(self.load_preview)
        page.verify_button.clicked.connect(self.check_integrity)
        page.tabs.currentChanged.connect(self.tab_changed)
        page.cancel_button.clicked.connect(self.cancel)
        try:
            self.window.dashboard.set_summary(self.results.summary())
        except (OSError, ValueError, KeyError) as exc:
            self.window.dashboard.set_error(str(exc))
        page.dataset_buttons[self.name].setChecked(True)
        self.select(self.name)

    def select(self, name):
        self.cancel()
        self.name = name
        page = self.window.dataset
        page.dataset_buttons[name].setChecked(True)
        page.show_metadata(self.repository.info[name])
        page.table.clear()
        page.table.setRowCount(0)
        page.table.setColumnCount(0)
        page.preview_note.setText("Preview sedang disiapkan")
        if page.tabs.currentIndex() == 0:
            self.load_preview()
        else:
            self.check_integrity()

    def tab_changed(self, index):
        self.cancel()
        if index == 0:
            self.load_preview()
        else:
            self.check_integrity()

    def _start(self, operation):
        self.cancel()
        self.request_id += 1
        page = self.window.dataset
        worker = DatasetWorker(self.repository, operation, self.name, self.request_id, int(page.limit.currentText()))
        worker.complete.connect(self._complete)
        worker.failed.connect(self._failed)
        worker.cancelled.connect(self._cancelled)
        worker.progress.connect(self._progress)
        worker.finished.connect(lambda w=worker: self._finished(w))
        self.workers.append(worker)
        self.active = worker
        page.busy("Memuat preview…" if operation == "preview" else "Memeriksa checksum SHA-256…", True)
        worker.start()

    def load_preview(self):
        self._start("preview")

    def check_integrity(self):
        if self.name in self.integrity_cache:
            self._show_integrity(self.integrity_cache[self.name])
            return
        self._start("integrity")

    def cancel(self):
        if self.active is not None and self.active.isRunning():
            self.active.cancel()
        self.request_id += 1
        self.active = None
        self.window.dataset.busy("Proses dibatalkan", False)

    def _complete(self, request_id, result):
        if request_id != self.request_id:
            return
        if self.active is not None and self.active.operation == "preview":
            header, values = result
            self.window.dataset.show_preview(header, values)
            self.window.dataset.busy(f"Preview {len(values)} record berhasil dimuat", False)
        else:
            self.integrity_cache[self.name] = result
            self._show_integrity(result)
        self.active = None

    def _show_integrity(self, result):
        page = self.window.dataset
        status = "COCOK" if result["size_match"] and result["hash_match"] else "TIDAK COCOK"
        page.meta_actual.setText(f"SHA-256 aktual: {result['sha256']}\nUkuran aktual: {result['size']:,} byte · {status}".replace(",", "."))
        page.busy(f"Integritas dataset: {status}", False)

    def _failed(self, request_id, error):
        if request_id == self.request_id:
            self.window.dataset.busy("Gagal: " + error, False)
            self.active = None

    def _cancelled(self, request_id):
        if request_id == self.request_id:
            self.window.dataset.busy("Proses dibatalkan", False)
            self.active = None

    def _progress(self, request_id, done, total):
        if request_id == self.request_id and total:
            self.window.dataset.progress.setValue(min(100, int(done * 100 / total)))

    def _finished(self, worker):
        if worker in self.workers:
            self.workers.remove(worker)

    def close(self):
        self.crypto.close()
        for worker in tuple(self.workers):
            worker.cancel()
        for worker in tuple(self.workers):
            worker.wait(5000)
