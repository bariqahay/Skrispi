"""Qt controller for the manual PyPy demonstration process."""
from __future__ import annotations

import base64
import json

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import QApplication

from .crypto_ipc import CryptoProcess

MAX_DEMO = 16 * 1024


class CryptoTask(QThread):
    complete = Signal(int, object)
    failed = Signal(int, str)

    def __init__(self, generation: int, process: CryptoProcess, payload: dict):
        super().__init__()
        self.generation = generation
        self.process = process
        self.payload = payload

    def run(self):
        try:
            self.complete.emit(self.generation, self.process.request(self.payload))
        except (OSError, RuntimeError, ValueError, json.JSONDecodeError):
            self.failed.emit(self.generation, "Operasi gagal atau worker PyPy tidak tersedia")


class CryptoController:
    def __init__(self, page):
        self.page = page
        self.process = CryptoProcess()
        self.generation = 0
        self.active = None
        self.tasks = []
        self.packet = None
        self.mode = None
        page.select_sender.clicked.connect(lambda: page.select_role(1))
        page.select_receiver.clicked.connect(lambda: page.select_role(2))
        page.sender_back.clicked.connect(lambda: page.select_role(0))
        page.receiver_back.clicked.connect(lambda: page.select_role(0))
        page.encrypt_button.clicked.connect(self.encrypt)
        page.decrypt_button.clicked.connect(self.decrypt)
        page.forward_button.clicked.connect(self.forward)
        page.sender_clear.clicked.connect(self.clear)
        page.receiver_clear.clicked.connect(self.clear)
        page.sender_copy.clicked.connect(self.copy_packet)
        page.receiver_copy.clicked.connect(self.copy_plaintext)
        page.sender_cancel.clicked.connect(self.cancel)
        page.receiver_cancel.clicked.connect(self.cancel)
        page.hmac.toggled.connect(self.mode_changed)
        self._busy(False)

    def _busy(self, active):
        self.page.encrypt_button.setEnabled(not active)
        self.page.decrypt_button.setEnabled(not active)
        self.page.sender_cancel.setEnabled(active)
        self.page.receiver_cancel.setEnabled(active)
        self.page.hmac.setEnabled(not active)

    def _start(self, action, payload):
        if self.active is not None:
            return
        self.generation += 1
        task = CryptoTask(self.generation, self.process, {"action": action, **payload})
        task.complete.connect(self._complete)
        task.failed.connect(self._failed)
        task.finished.connect(lambda t=task: self._finished(t))
        self.active = task
        self.tasks.append(task)
        self._busy(True)
        if action == "encrypt":
            self.page.sender_status.setText("Memproses dengan PyPy Full Manual…")
        else:
            self.page.receiver_status.setText("Memverifikasi dan mendekripsi…")
        task.start()

    def encrypt(self):
        plaintext = self.page.plaintext.toPlainText().encode("utf-8")
        if not plaintext:
            self.page.sender_status.setText("Plaintext tidak boleh kosong")
            return
        if len(plaintext) > MAX_DEMO:
            self.page.sender_status.setText("Batas plaintext 16 KiB UTF-8 terlampaui")
            return
        self.mode = self.page.hmac.isChecked()
        self._start("encrypt", {"plaintext": base64.b64encode(plaintext).decode("ascii"),
                                "authenticated": self.mode})

    def decrypt(self):
        if self.mode is None:
            self.page.receiver_status.setText("Sesi belum tersedia; lakukan enkripsi dahulu")
            return
        fields = {"ciphertext": self.page.receiver_ciphertext.toPlainText().strip(),
                  "iv": self.page.receiver_iv.toPlainText().strip(),
                  "encapsulated_key": self.page.receiver_encapsulation.toPlainText().strip(),
                  "tag": self.page.receiver_tag.toPlainText().strip(),
                  "authenticated": self.mode}
        self.page.output_plaintext.clear()
        self.page.auth_status.setText("Autentikasi: sedang diperiksa" if self.mode else "Mode tanpa HMAC")
        self._start("decrypt", fields)

    def _complete(self, generation, reply):
        if generation != self.generation:
            return
        self.active = None
        self._busy(False)
        if "ciphertext" in reply:
            self.packet = reply
            self.page.show_packet(reply)
            self.page.sender_status.setText("Enkripsi selesai · backend " + reply["backend"])
        elif reply.get("accepted"):
            try:
                plaintext = base64.b64decode(reply["plaintext"], validate=True).decode("utf-8")
            except (ValueError, UnicodeDecodeError):
                self.page.receiver_status.setText("Hasil bukan teks UTF-8 valid")
                return
            self.page.output_plaintext.setPlainText(plaintext)
            self.page.auth_status.setText("Autentikasi: " + reply["authentication"])
            self.page.receiver_status.setText("Dekripsi selesai")
        else:
            self.page.output_plaintext.clear()
            self.page.auth_status.setText("Autentikasi: DITOLAK" if self.mode else "Dekripsi ditolak")
            self.page.receiver_status.setText(reply.get("error", "Dekripsi gagal"))

    def _failed(self, generation, error):
        if generation != self.generation:
            return
        self.active = None
        self._busy(False)
        self.page.sender_status.setText(error)
        self.page.receiver_status.setText(error)
        self.page.auth_status.setText("Autentikasi: tidak berhasil")
        self.page.output_plaintext.clear()
        self._end_session()
        self._clear_outputs()

    def _finished(self, task):
        if task in self.tasks:
            self.tasks.remove(task)

    def _end_session(self):
        self.process.close()
        self.process = CryptoProcess()
        self.packet = None
        self.mode = None

    def cancel(self):
        self.generation += 1
        self.active = None
        self._end_session()
        self._busy(False)
        self.page.sender_status.setText("Proses dibatalkan; sesi baru diperlukan")
        self.page.receiver_status.setText("Proses dibatalkan; sesi baru diperlukan")
        self.page.auth_status.setText("Autentikasi: belum diperiksa")
        self._clear_outputs()

    def _clear_outputs(self):
        for field in (self.page.sender_ciphertext, self.page.sender_iv,
                      self.page.sender_encapsulation, self.page.sender_tag,
                      self.page.receiver_ciphertext, self.page.receiver_iv,
                      self.page.receiver_encapsulation, self.page.receiver_tag,
                      self.page.output_plaintext):
            field.clear()

    def clear(self):
        self.cancel()
        self.page.plaintext.clear()
        self.page.sender_status.setText("Input dan sesi dibersihkan")
        self.page.receiver_status.setText("Input dan sesi dibersihkan")

    def mode_changed(self, checked):
        self.cancel()
        self.page.sender_status.setText("Mode berubah; sesi baru diperlukan")
        self.page.receiver_mode.setText("Mode: HMAC aktif" if checked else "Mode: tanpa HMAC")

    def forward(self):
        if self.packet is not None:
            self.page.forward_packet(self.packet)
        else:
            self.page.sender_status.setText("Belum ada hasil untuk diteruskan")

    def copy_packet(self):
        if self.packet is not None:
            fields = {k: self.packet[k] for k in ("ciphertext", "iv", "encapsulated_key", "tag", "authenticated")}
            QApplication.clipboard().setText(json.dumps(fields, indent=2))
            self.page.sender_status.setText("Hasil demonstrasi disalin")

    def copy_plaintext(self):
        value = self.page.output_plaintext.toPlainText()
        if value:
            QApplication.clipboard().setText(value)
            self.page.receiver_status.setText("Plaintext disalin")

    def close(self):
        self.generation += 1
        self._end_session()
        for task in tuple(self.tasks):
            task.wait(5000)
