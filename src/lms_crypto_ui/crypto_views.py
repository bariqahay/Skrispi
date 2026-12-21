"""Role-first cryptography demonstration page. No algorithms live here."""
from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QCheckBox, QFrame, QHBoxLayout, QLabel, QPlainTextEdit,
    QPushButton, QScrollArea, QStackedWidget, QVBoxLayout, QWidget)

from .views import button, card, label, page_shell


def field(title: str, *, read_only: bool = False, height: int = 62):
    wrapper = QVBoxLayout()
    wrapper.setSpacing(5)
    wrapper.addWidget(label(title))
    edit = QPlainTextEdit()
    edit.setReadOnly(read_only)
    edit.setFixedHeight(height)
    wrapper.addWidget(edit)
    return wrapper, edit


class CryptoPage(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("page")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        self.scroll = scroll
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        shell, col = page_shell("Cryptography", "Demonstrasi satu sesi RSA-KEM dan AES-256-CTR manual.")
        self.roles = QStackedWidget()
        self.roles.addWidget(self._selection())
        self.roles.addWidget(self._sender())
        self.roles.addWidget(self._receiver())
        col.addWidget(self.roles)
        col.addStretch()
        scroll.setWidget(shell)
        outer.addWidget(scroll)

    def _selection(self):
        panel = QWidget()
        col = QVBoxLayout(panel)
        col.setContentsMargins(0, 8, 0, 0)
        col.setSpacing(14)
        col.addWidget(label("Pilih peran demonstrasi", "title"))
        col.addWidget(label("Sender mengenkripsi data; Receiver memeriksa dan mendekripsi hasil dalam aplikasi yang sama.", "subtle"))
        row = QHBoxLayout()
        row.setSpacing(14)
        sender = QVBoxLayout()
        sender.setContentsMargins(22, 24, 22, 24)
        sender.setSpacing(10)
        sender.addWidget(label("Sender / Encryption", "title"))
        sender.addWidget(label("Masukkan plaintext dan buat paket demonstrasi."))
        self.select_sender = button("Buka Sender →", "primary")
        sender.addWidget(self.select_sender)
        row.addWidget(card(sender), 1)
        receiver = QVBoxLayout()
        receiver.setContentsMargins(22, 24, 22, 24)
        receiver.setSpacing(10)
        receiver.addWidget(label("Receiver / Decryption", "title"))
        receiver.addWidget(label("Periksa autentikasi dan lihat hasil dekripsi."))
        self.select_receiver = button("Buka Receiver →", "primary")
        receiver.addWidget(self.select_receiver)
        row.addWidget(card(receiver), 1)
        col.addLayout(row)
        col.addStretch()
        return panel

    def _sender(self):
        panel = QWidget()
        col = QVBoxLayout(panel)
        col.setContentsMargins(0, 8, 0, 0)
        col.setSpacing(10)
        header = QHBoxLayout()
        header.addWidget(label("Sender / Encryption", "title"))
        header.addStretch()
        self.sender_back = button("← Kembali ke Pemilihan Peran")
        header.addWidget(self.sender_back)
        col.addLayout(header)
        input_box, self.plaintext = field("Plaintext UTF-8 (maksimum 16 KiB)", height=86)
        col.addLayout(input_box)
        controls = QHBoxLayout()
        self.hmac = QCheckBox("Gunakan HMAC-SHA256")
        self.hmac.setChecked(True)
        controls.addWidget(self.hmac)
        controls.addStretch()
        self.encrypt_button = button("Encrypt", "primary")
        self.sender_clear = button("Clear")
        self.sender_copy = button("Copy Result")
        self.sender_cancel = button("Cancel")
        for action in (self.encrypt_button, self.sender_clear, self.sender_copy, self.sender_cancel):
            controls.addWidget(action)
        col.addLayout(controls)
        self.sender_status = label("Siap", "subtle")
        col.addWidget(self.sender_status)
        box = QVBoxLayout()
        box.setContentsMargins(16, 14, 16, 14)
        box.setSpacing(7)
        box.addWidget(label("Hasil enkripsi (Base64)", "title"))
        for title, attr, height in (("Ciphertext", "sender_ciphertext", 62),
                                    ("IV", "sender_iv", 43),
                                    ("Encapsulated key", "sender_encapsulation", 62),
                                    ("HMAC tag", "sender_tag", 43)):
            layout, edit = field(title, read_only=True, height=height)
            setattr(self, attr, edit)
            box.addLayout(layout)
        self.forward_button = button("Teruskan ke Receiver →", "primary")
        box.addWidget(self.forward_button)
        col.addWidget(card(box))
        return panel

    def _receiver(self):
        panel = QWidget()
        col = QVBoxLayout(panel)
        col.setContentsMargins(0, 8, 0, 0)
        col.setSpacing(9)
        header = QHBoxLayout()
        header.addWidget(label("Receiver / Decryption", "title"))
        header.addStretch()
        self.receiver_back = button("← Kembali ke Pemilihan Peran")
        header.addWidget(self.receiver_back)
        col.addLayout(header)
        col.addWidget(label("Parameter Base64 dapat diubah untuk menguji penolakan manipulasi.", "subtle"))
        for title, attr, height in (("Ciphertext", "receiver_ciphertext", 66),
                                    ("IV", "receiver_iv", 44),
                                    ("Encapsulated key", "receiver_encapsulation", 66),
                                    ("HMAC tag", "receiver_tag", 44)):
            layout, edit = field(title, height=height)
            setattr(self, attr, edit)
            col.addLayout(layout)
        controls = QHBoxLayout()
        self.receiver_mode = label("Mode: HMAC aktif", "subtle")
        controls.addWidget(self.receiver_mode)
        controls.addStretch()
        self.decrypt_button = button("Decrypt", "primary")
        self.receiver_clear = button("Clear")
        self.receiver_copy = button("Copy Result")
        self.receiver_cancel = button("Cancel")
        for action in (self.decrypt_button, self.receiver_clear, self.receiver_copy, self.receiver_cancel):
            controls.addWidget(action)
        col.addLayout(controls)
        self.auth_status = label("Autentikasi: belum diperiksa", "subtle")
        self.receiver_status = label("Siap", "subtle")
        col.addWidget(self.auth_status)
        col.addWidget(self.receiver_status)
        layout, self.output_plaintext = field("Plaintext hasil (read-only)", read_only=True, height=70)
        col.addLayout(layout)
        return panel

    def select_role(self, index: int):
        self.roles.setCurrentIndex(index)
        QTimer.singleShot(0, lambda: self.scroll.verticalScrollBar().setValue(0))

    def show_packet(self, packet: dict):
        for field_name, key in (("sender_ciphertext", "ciphertext"), ("sender_iv", "iv"),
                                ("sender_encapsulation", "encapsulated_key"), ("sender_tag", "tag")):
            getattr(self, field_name).setPlainText(packet[key])

    def forward_packet(self, packet: dict):
        for field_name, key in (("receiver_ciphertext", "ciphertext"), ("receiver_iv", "iv"),
                                ("receiver_encapsulation", "encapsulated_key"), ("receiver_tag", "tag")):
            getattr(self, field_name).setPlainText(packet[key])
        self.receiver_mode.setText("Mode: HMAC aktif" if packet["authenticated"] else "Mode: tanpa HMAC")
        self.auth_status.setText("Autentikasi: belum diperiksa")
        self.output_plaintext.clear()
        self.select_role(2)
