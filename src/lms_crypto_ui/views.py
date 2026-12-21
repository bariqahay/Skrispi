"""Qt Widgets shell, Dashboard, Dataset Explorer, and role-based Cryptography."""
from __future__ import annotations
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QButtonGroup, QComboBox, QFrame, QHBoxLayout, QLabel,
    QMainWindow, QProgressBar, QPushButton, QScrollArea, QSizePolicy, QStackedWidget,
    QTabWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from .styles import STYLESHEET

MENU = ("Dashboard", "Dataset Explorer", "Cryptography", "Security Results",
        "Performance Results", "Research Documentation")
DATASETS = ("studentInfo.csv", "studentAssessment.csv", "studentVle.csv")


def label(text, name=""):
    widget = QLabel(text)
    if name:
        widget.setObjectName(name)
    widget.setWordWrap(True)
    return widget


def button(text, name="secondary"):
    widget = QPushButton(text)
    widget.setObjectName(name)
    widget.setCursor(Qt.CursorShape.PointingHandCursor)
    return widget


def card(layout=None, kind="card"):
    widget = QWidget()
    widget.setObjectName(kind)
    if layout is not None:
        widget.setLayout(layout)
    return widget


def page_shell(heading, subtitle):
    page = QWidget()
    page.setObjectName("page")
    outer = QVBoxLayout(page)
    outer.setContentsMargins(28, 24, 28, 24)
    outer.setSpacing(16)
    outer.addWidget(label("PENELITIAN / OULAD", "eyebrow"))
    outer.addWidget(label(heading, "title"))
    outer.addWidget(label(subtitle, "subtle"))
    return page, outer


class DashboardPage(QWidget):
    open_dataset = Signal()

    def __init__(self):
        super().__init__()
        self.setObjectName("page")
        wrapper = QVBoxLayout(self)
        wrapper.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        page, col = page_shell("Riset kriptografi dalam satu workspace.",
                "Jelajahi dataset OULAD dan ringkasan hasil penelitian Python yang tersimpan.")
        hero_col = QVBoxLayout()
        hero_col.setContentsMargins(22, 18, 22, 18)
        hero_col.setSpacing(10)
        hero_col.addWidget(label("ARSIP PENELITIAN · D07–D09", "eyebrow"))
        hero_col.addWidget(label("Eksperimen selesai.\nMulai dari memahami datanya.", "title"))
        hero_col.addWidget(label("Ringkasan berasal dari hasil PyPy Full Manual yang tervalidasi.", "subtle"))
        self.dataset_button = button("Buka Dataset Explorer  →", "primary")
        self.dataset_button.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.dataset_button.clicked.connect(self.open_dataset)
        hero_col.addWidget(self.dataset_button)
        col.addWidget(card(hero_col, "hero"))
        metrics = QHBoxLayout()
        metrics.setSpacing(12)
        self.metric_labels = []
        for title in ("Tabel OULAD", "Sesi keamanan", "Skenario performa"):
            box = QVBoxLayout()
            box.setContentsMargins(18, 16, 18, 16)
            value = label("—", "metric")
            self.metric_labels.append(value)
            box.addWidget(value)
            box.addWidget(label(title))
            metrics.addWidget(card(box))
        col.addLayout(metrics)
        lower = QHBoxLayout()
        lower.setSpacing(12)
        architecture = QVBoxLayout()
        architecture.setContentsMargins(18, 18, 18, 18)
        architecture.addWidget(label("Arsitektur kriptografi", "title"))
        for text in ("RSA-KEM · 2048 bit", "KDF2-SHA256 · derivasi subkunci", "AES-256-CTR · implementasi manual", "HMAC-SHA256 · Encrypt-then-MAC"):
            architecture.addWidget(label(text))
        architecture.addStretch()
        lower.addWidget(card(architecture), 3)
        findings = QVBoxLayout()
        findings.setContentsMargins(18, 18, 18, 18)
        findings.addWidget(label("Hasil Python tersimpan", "title"))
        self.correctness = label("Memuat…")
        self.tamper = label("Memuat…")
        findings.addWidget(self.correctness)
        findings.addWidget(self.tamper)
        findings.addWidget(label("Pengujian pada skenario terkontrol; bukan bukti keamanan formal.", "subtle"))
        findings.addStretch()
        lower.addWidget(card(findings), 2)
        col.addLayout(lower)
        col.addStretch()
        scroll.setWidget(page)
        wrapper.addWidget(scroll)

    def set_summary(self, data):
        for field, value in zip(self.metric_labels, (data["tables"], data["security_sessions"], data["performance_scenarios"])):
            field.setText(f"{value:,}".replace(",", "."))
        self.correctness.setText(f"Correctness: {data['correctness']:,}/{data['correctness']:,} cocok".replace(",", "."))
        self.tamper.setText(f"Tamper rejection: {data['tamper']:,}/{data['tamper']:,} ditolak".replace(",", "."))

    def set_error(self, message):
        self.correctness.setText("Hasil D09 tidak tersedia/terverifikasi")
        self.tamper.setText(message)


class DatasetPage(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("page")
        wrapper = QVBoxLayout(self)
        wrapper.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        page, col = page_shell("Kenali data sebelum eksperimen.",
                "Preview terbatas dari CSV asli, dibaca bertahap tanpa mengubah dataset.")
        row = QHBoxLayout()
        row.setSpacing(9)
        self.dataset_buttons = {}
        group = QButtonGroup(self)
        group.setExclusive(True)
        for name in DATASETS:
            item = button(name, "selector")
            item.setCheckable(True)
            group.addButton(item)
            self.dataset_buttons[name] = item
            row.addWidget(item)
        row.addStretch()
        col.addLayout(row)
        self.tabs = QTabWidget()
        preview = QWidget()
        pcol = QVBoxLayout(preview)
        pcol.setContentsMargins(18, 18, 18, 18)
        controls = QHBoxLayout()
        controls.addWidget(label("Preview awal"))
        controls.addStretch()
        controls.addWidget(label("Record", "subtle"))
        self.limit = QComboBox()
        self.limit.addItems(("25", "50", "100"))
        controls.addWidget(self.limit)
        self.reload_button = button("Muat ulang")
        controls.addWidget(self.reload_button)
        pcol.addLayout(controls)
        self.table = QTableWidget()
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setMinimumHeight(280)
        pcol.addWidget(self.table)
        self.preview_note = label("Belum dimuat", "subtle")
        pcol.addWidget(self.preview_note)
        metadata = QWidget()
        mcol = QVBoxLayout(metadata)
        mcol.setContentsMargins(22, 20, 22, 20)
        mcol.setSpacing(14)
        mcol.addWidget(label("Metadata dataset dan integritas", "title"))
        self.meta_name = label("—")
        self.meta_records = label("—")
        self.meta_size = label("—")
        self.meta_header = label("—")
        self.meta_expected = label("—")
        self.meta_actual = label("Checksum belum diperiksa")
        for item in (self.meta_name, self.meta_records, self.meta_size, self.meta_header, self.meta_expected, self.meta_actual):
            item.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            mcol.addWidget(item)
        self.verify_button = button("Periksa SHA-256", "primary")
        self.verify_button.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        mcol.addWidget(self.verify_button)
        mcol.addWidget(label("Jumlah record dan checksum acuan berasal dari metadata D07; pemeriksaan SHA-256 membaca file asli di background.", "subtle"))
        mcol.addStretch()
        self.tabs.addTab(preview, "Preview Data")
        self.tabs.addTab(metadata, "Metadata & Integritas")
        col.addWidget(self.tabs)
        status = QHBoxLayout()
        self.status = label("Siap", "subtle")
        status.addWidget(self.status, 1)
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        self.progress.setMaximumWidth(140)
        status.addWidget(self.progress)
        self.cancel_button = button("Batalkan")
        self.cancel_button.setVisible(False)
        status.addWidget(self.cancel_button)
        col.addLayout(status)
        col.addStretch()
        scroll.setWidget(page)
        wrapper.addWidget(scroll)

    def show_metadata(self, info):
        self.meta_name.setText(f"Tabel: {info.name}")
        self.meta_records.setText(f"Jumlah record: {info.records:,} (metadata D07)".replace(",", "."))
        self.meta_size.setText(f"Ukuran acuan: {info.size:,} byte".replace(",", "."))
        self.meta_header.setText("Header: " + ", ".join(info.header))
        self.meta_expected.setText("SHA-256 acuan: " + info.sha256)
        self.meta_actual.setText("Checksum belum diperiksa")

    def show_preview(self, header, values):
        self.table.clear()
        self.table.setColumnCount(len(header))
        self.table.setHorizontalHeaderLabels(header)
        self.table.setRowCount(len(values))
        for i, row in enumerate(values):
            for j, value in enumerate(row):
                self.table.setItem(i, j, QTableWidgetItem(value))
        self.table.resizeColumnsToContents()
        self.preview_note.setText(f"{len(values)} record awal ditampilkan · header dan kolom preview valid · bukan validasi seluruh CSV")

    def busy(self, text, active):
        self.status.setText(text)
        self.cancel_button.setVisible(active)
        self.progress.setVisible(active)
        if active:
            self.progress.setValue(0)


class MainWindow(QMainWindow):
    def __init__(self, research_root: Path | None = None):
        super().__init__()
        self.setWindowTitle("LMS Crypto Research — Python")
        self.resize(1160, 760)
        self.setMinimumSize(1024, 700)
        self.setStyleSheet(STYLESHEET)
        root = QWidget()
        self.setCentralWidget(root)
        row = QHBoxLayout(root)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(222)
        nav = QVBoxLayout(sidebar)
        nav.setContentsMargins(16, 24, 16, 22)
        nav.setSpacing(9)
        nav.addWidget(label("LMS Crypto", "brand"))
        nav.addWidget(label("RESEARCH WORKSPACE", "brandSub"))
        nav.addSpacing(30)
        nav.addWidget(label("WORKSPACE", "sidebarLabel"))
        self.nav_buttons = []
        icons = ("▦", "▤", "▣", "◇", "⌁", "▧")
        for icon, title in zip(icons, MENU):
            item = button(f"{icon}    {title}", "nav")
            item.setCheckable(True)
            item.clicked.connect(lambda _checked=False, index=len(self.nav_buttons): self.navigate(index))
            nav.addWidget(item)
            self.nav_buttons.append(item)
        nav.addStretch()
        nav.addWidget(label("D10 / TAHAP C", "sidebarLabel"))
        nav.addWidget(label("UI Python · hasil tersimpan", "brandSub"))
        row.addWidget(sidebar)
        right = QWidget()
        right_col = QVBoxLayout(right)
        right_col.setContentsMargins(0, 0, 0, 0)
        right_col.setSpacing(0)
        top = QWidget()
        top.setObjectName("topbar")
        top_row = QHBoxLayout(top)
        top_row.setContentsMargins(28, 13, 28, 13)
        self.breadcrumb = label("Workspace  /  Dashboard", "subtle")
        self.breadcrumb.setWordWrap(False)
        top_row.addWidget(self.breadcrumb)
        top_row.addStretch()
        badge = label("PENELITIAN TERKONTROL", "eyebrow")
        badge.setWordWrap(False)
        top_row.addWidget(badge)
        right_col.addWidget(top)
        self.stack = QStackedWidget()
        self.dashboard = DashboardPage()
        self.dataset = DatasetPage()
        self.stack.addWidget(self.dashboard)
        self.stack.addWidget(self.dataset)
        from .crypto_views import CryptoPage
        self.crypto = CryptoPage()
        self.stack.addWidget(self.crypto)
        from .research_archive import ResearchArchive
        from .results_views import SecurityPage, PerformancePage, DocumentationPage
        try:
            archive = ResearchArchive(research_root) if research_root is not None else ResearchArchive()
            error = ""
        except (OSError, ValueError, KeyError) as exc:
            archive, error = None, str(exc)
        self.research_archive = archive
        self.security = SecurityPage(archive, error)
        self.performance = PerformancePage(archive, error)
        self.documentation = DocumentationPage(archive, error)
        for page in (self.security, self.performance, self.documentation):
            self.stack.addWidget(page)
        right_col.addWidget(self.stack)
        row.addWidget(right, 1)
        self.dashboard.open_dataset.connect(lambda: self.navigate(1))
        self.navigate(0)
        self.controller = None

    def navigate(self, index):
        self.stack.setCurrentIndex(index)
        if index == 2:
            self.crypto.select_role(0)
        self.breadcrumb.setText("Workspace  /  " + MENU[index])
        for i, item in enumerate(self.nav_buttons):
            item.setChecked(i == index)

    def closeEvent(self, event):
        if self.controller is not None:
            self.controller.close()
        super().closeEvent(event)
