"""Read-only security/performance results and concise research documentation."""
from __future__ import annotations

import math

from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QScrollArea,
    QTabWidget, QTableWidget, QTableWidgetItem, QTextBrowser, QToolTip,
    QVBoxLayout, QWidget)

from .views import card, label, page_shell

PAYLOADS = (1000, 10000, 100000, 1000000, 10000000)
PAYLOAD_LABELS = ("1 KB", "10 KB", "100 KB", "1 MB", "10 MB")


def scroll_page(title, subtitle):
    host = QWidget()
    host.setObjectName("page")
    wrap = QVBoxLayout(host)
    wrap.setContentsMargins(0, 0, 0, 0)
    scroll = QScrollArea()
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    scroll.setWidgetResizable(True)
    inside, col = page_shell(title, subtitle)
    wrap.addWidget(scroll)
    scroll.setWidget(inside)
    return host, col, scroll


def verified_image(path, tooltip="Grafik final D09; nilai presisi ada pada tabel CSV terverifikasi"):
    item = QLabel()
    pix = QPixmap(str(path))
    if pix.isNull():
        raise ValueError(f"Gambar tidak dapat dibaca: {path.name}")
    item.setPixmap(pix.scaledToWidth(680, Qt.TransformationMode.SmoothTransformation))
    item.setToolTip(tooltip)
    item.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
    return item


def table(headers, rows):
    widget = QTableWidget()
    widget.setColumnCount(len(headers))
    widget.setHorizontalHeaderLabels(headers)
    widget.setRowCount(len(rows))
    widget.setAlternatingRowColors(True)
    widget.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    widget.setMinimumHeight(210)
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            cell = QTableWidgetItem(str(value))
            cell.setToolTip(str(value))
            cell.setData(Qt.ItemDataRole.UserRole, str(value))
            widget.setItem(i, j, cell)
    widget.resizeColumnsToContents()
    return widget


class GroupedBarChart(QWidget):
    """Interactive mean±sample-SD U05/U06 plot from verified D09 CSV rows."""

    def __init__(self, rows: list[dict], unit: str, logarithmic: bool):
        super().__init__()
        self.rows = rows
        self.unit = unit
        self.logarithmic = logarithmic
        self.setMinimumHeight(330)
        self.setMouseTracking(True)
        self.hitboxes = []

    def tooltip_for(self, payload: int, component: str) -> str:
        r = next(x for x in self.rows if int(x["payload_bytes"]) == payload and x["component"] == component)
        direction = "Enkripsi" if component == "ENCRYPT_BATCH" else "Dekripsi"
        return (f"{PAYLOAD_LABELS[PAYLOADS.index(payload)]} · {direction} · HMAC aktif\n"
                f"mean {r['mean']} {self.unit}; sample SD {r['sample_sd']} {self.unit}; n={r['n']}")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#ffffff"))
        left, top, right, bottom = 72, 40, self.width()-38, self.height()-58
        self.hitboxes = []
        if right <= left + 100:
            return
        values = [r["mean_value"] + r["sd_value"] for r in self.rows]
        ymax = 30000.0 if self.logarithmic else max(1.6, max(values) * 1.1)
        ymin = 1.0 if self.logarithmic else 0.0
        def y(value):
            if self.logarithmic:
                return bottom - (math.log10(max(ymin, value))-math.log10(ymin)) / (math.log10(ymax)-math.log10(ymin))*(bottom-top)
            return bottom - (value/ymax)*(bottom-top)
        painter.setPen(QPen(QColor("#cbd8df"), 1))
        ticks = (1, 10, 100, 1000, 10000) if self.logarithmic else (0, .4, .8, 1.2, 1.6)
        for tick in ticks:
            yy = y(tick)
            painter.drawLine(left, int(yy), right, int(yy))
            painter.setPen(QColor("#46616f"))
            painter.drawText(8, int(yy)+4, f"{tick:g}")
            painter.setPen(QPen(QColor("#cbd8df"), 1))
        painter.setPen(QColor("#173448"))
        painter.setFont(QFont("Segoe UI", 9))
        painter.drawText(left, 21, self.unit + (" · skala log" if self.logarithmic else ""))
        group_width = (right-left)/5
        colors = {"ENCRYPT_BATCH": QColor("#087d80"), "DECRYPT_BATCH": QColor("#255d9e")}
        for i, payload in enumerate(PAYLOADS):
            center = left + group_width*(i+.5)
            for offset, component in ((-1, "ENCRYPT_BATCH"), (1, "DECRYPT_BATCH")):
                row = next(r for r in self.rows if int(r["payload_bytes"]) == payload and r["component"] == component)
                x = center + offset*16 - 12
                ym = y(row["mean_value"])
                rect = QRectF(x, ym, 24, bottom-ym)
                painter.fillRect(rect, colors[component])
                painter.setPen(QPen(colors[component], 1.4))
                xmid = int(x+12)
                high = int(y(row["mean_value"]+row["sd_value"]))
                low = int(y(max(ymin,row["mean_value"]-row["sd_value"])))
                painter.drawLine(xmid, high, xmid, low)
                painter.drawLine(xmid-5, high, xmid+5, high)
                painter.drawLine(xmid-5, low, xmid+5, low)
                painter.setPen(QColor("#173448"))
                painter.setFont(QFont("Segoe UI", 8))
                value = row['mean_value']
                text = f"{value:,.0f}" if value >= 100 else f"{value:.3g}"
                label_x = x-42 if offset == -1 else x+8
                painter.drawText(QRectF(label_x, max(top-4, high-23), 58, 18),
                                 Qt.AlignmentFlag.AlignCenter, text)
                self.hitboxes.append((QRectF(x-3, high-4, 30, bottom-high+8), payload, component))
            painter.setPen(QColor("#173448"))
            painter.drawText(QRectF(center-42, bottom+7, 84, 21), Qt.AlignmentFlag.AlignCenter, PAYLOAD_LABELS[i])
        painter.fillRect(QRectF(left+10, self.height()-24, 12, 10), colors["ENCRYPT_BATCH"])
        painter.fillRect(QRectF(left+125, self.height()-24, 12, 10), colors["DECRYPT_BATCH"])
        painter.drawText(left+27, self.height()-14, "Enkripsi")
        painter.drawText(left+142, self.height()-14, "Dekripsi")
        painter.end()

    def mouseMoveEvent(self, event):
        for rect, payload, component in self.hitboxes:
            if rect.contains(event.position()):
                QToolTip.showText(event.globalPosition().toPoint(), self.tooltip_for(payload, component), self)
                return
        QToolTip.hideText()


class SecurityPage(QWidget):
    def __init__(self, archive=None, error=""):
        super().__init__()
        host, col, self.scroll = scroll_page("Security Results", "Hasil D07/D09 Python · data penelitian tersimpan")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(host)
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("QTabBar::tab { padding: 8px 10px; }")
        self.payload_filter = QComboBox()
        self.payload_filter.addItem("Semua payload", None)
        for size, name in zip(PAYLOADS, PAYLOAD_LABELS):
            self.payload_filter.addItem(name, size)
        if archive is None:
            col.addWidget(label("Hasil tidak dapat ditampilkan: " + error, "title"))
            return
        self.archive = archive
        outcomes = archive.csv("security-outcomes.csv")
        correctness = sum(int(r["successes"]) for r in outcomes if r["metric"] == "CORRECTNESS")
        tamper = sum(int(r["successes"]) for r in outcomes if r["metric"] == "TAMPER")
        col.addWidget(label(f"Correctness {correctness:,}/{correctness:,} · Tamper ditolak {tamper:,}/{tamper:,}".replace(",", "."), "title"))
        col.addWidget(label("Empiris pada skenario diuji; avalanche dan entropy bukan bukti keamanan formal.", "subtle"))
        controls = QHBoxLayout()
        controls.addWidget(label("Filter tabel statistik: payload"))
        controls.addWidget(self.payload_filter)
        controls.addStretch()
        col.addLayout(controls)
        col.addWidget(self.tabs)
        self.payload_filter.currentIndexChanged.connect(self.refresh_stats)
        self._build_tabs()
        self.refresh_stats()

    def _tab(self, title, image=None, note=""):
        widget = QWidget(); layout = QVBoxLayout(widget)
        layout.setContentsMargins(12, 12, 12, 12); layout.setSpacing(10)
        if image:
            layout.addWidget(verified_image(self.archive.chart_paths[image]))
        if note:
            layout.addWidget(label(note, "subtle"))
        self.tabs.addTab(widget, title)
        return layout

    def _build_tabs(self):
        outcomes = self.archive.csv("security-outcomes.csv")
        checks = self._tab("Correctness & Tamper", "U01")
        checks.addWidget(verified_image(self.archive.chart_paths["U02"]))
        checks.addWidget(table(("Metrik", "Lingkup", "Percobaan", "Berhasil", "%"),
                               [(r["metric"], r["scope"], r["attempts"], r["successes"], r["success_percent"]) for r in outcomes]))
        self.avalanche_layout = self._tab("Avalanche", "U03", "Mean±sample SD dihitung dari 30 mean sesi, masing-masing 8 pasangan per payload. Garis 50% bukan ambang aman.")
        self.entropy_layout = self._tab("Entropy", "U04", "Satu estimasi per ciphertext; 30 ciphertext per payload. Garis 8 bit/byte bukan ambang aman.")
        validation = self.archive.validation
        iv = self._tab("Kontrol & IV")
        iv.addWidget(label(f"Counter normal: {validation['d07_normal_counter_ranges']:,} rentang, overlap {validation['d07_normal_counter_overlap']}.".replace(",", ".")))
        iv.addWidget(label(f"Overlap {validation['d07_lab_overlap_pairs']} pasangan IV terjadi dalam perubahan IV terkontrol di laboratorium, bukan operasi normal."))
        iv.addWidget(label("Registri IV tidak persisten lintas restart; kontrol perubahan plaintext tercantum di tabel.", "subtle"))
        self.control_layout = iv

    def refresh_stats(self):
        chosen = self.payload_filter.currentData()
        rows = [r for r in self.archive.csv("security-statistics.csv")
                if chosen is None or int(r["payload_bytes"]) == chosen]
        self.visible_stats = rows
        for attr, metrics in (("avalanche_layout", ("AVALANCHE_KEY", "AVALANCHE_IV")),
                              ("entropy_layout", ("ENTROPY",)),
                              ("control_layout", ("CONTROL_PLAINTEXT",))):
            layout = getattr(self, attr)
            old = getattr(self, attr+"_table", None)
            if old is not None:
                layout.removeWidget(old); old.deleteLater()
            selected = [r for r in rows if r["metric"] in metrics]
            widget = table(("Metrik", "Payload", "Mean", "Sample SD", "n", "Satuan"),
                           [(r["metric"], PAYLOAD_LABELS[PAYLOADS.index(int(r["payload_bytes"]))],
                             r["mean"], r["sample_sd"], r["n"], r["unit"]) for r in selected])
            setattr(self, attr+"_table", widget)
            layout.addWidget(widget)


class PerformancePage(QWidget):
    def __init__(self, archive=None, error=""):
        super().__init__()
        host, col, self.scroll = scroll_page("Performance Results", "Hasil PRIMARY dan COMPONENT D08/D09 · PyPy Full Manual")
        layout = QVBoxLayout(self); layout.setContentsMargins(0, 0, 0, 0); layout.addWidget(host)
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet("QTabBar::tab { padding: 8px 10px; }")
        if archive is None:
            col.addWidget(label("Hasil tidak dapat ditampilkan: " + error, "title")); return
        self.archive = archive
        col.addWidget(label("Grafik payload: HMAC aktif · mean ± sample SD dari 30 pengamatan PRIMARY", "subtle"))
        col.addWidget(self.tabs)
        self._build_tabs()

    def _tab(self, title):
        widget=QWidget(); layout=QVBoxLayout(widget)
        layout.setContentsMargins(12, 12, 12, 12); layout.setSpacing(10)
        self.tabs.addTab(widget,title)
        return layout

    def _build_tabs(self):
        timing=self._tab("Waktu U05")
        self.time_chart=GroupedBarChart(self.archive.payload_series("elapsed_ms"), "ms", True)
        timing.addWidget(self.time_chart)
        timing.addWidget(label("Skala Y logaritmik karena rentang waktu beberapa orde; label batang tetap ms asli.","subtle"))
        throughput=self._tab("Throughput U06")
        self.throughput_chart=GroupedBarChart(self.archive.payload_series("throughput_MBps"), "MB/s", False)
        throughput.addWidget(self.throughput_chart)
        throughput.addWidget(label("Throughput dihitung per pengamatan, lalu mean dan sample SD dari 30 nilai.","subtle"))
        overhead=self._tab("HMAC U07")
        overhead.addWidget(verified_image(self.archive.chart_paths["U07"]))
        overhead.addWidget(label("Selisih waktu berpasangan dalam ms; nilai negatif dipertahankan. Baseline tanpa HMAC tidak memberi integritas setara.","subtle"))
        overhead.addWidget(table(("Skenario", "Arah", "Mean Δ ms", "Sample SD", "Min", "Maks", "Pasangan negatif"),
            [(r["scenario_id"], r["component"], r["mean"], r["sample_sd"], r["min"], r["max"], r["negative_pairs"])
             for r in self.archive.csv("hmac-overhead-statistics.csv") if r["metric"]=="delta_ms"]))
        scale=self._tab("Skalabilitas U09–U10")
        scale.addWidget(verified_image(self.archive.chart_paths["U09"]))
        scale.addWidget(verified_image(self.archive.chart_paths["U10"]))
        scale.addWidget(label("Growth ratio nominal 10×; kecenderungan empiris tidak membuktikan Big-Theta formal.","subtle"))
        details=self._tab("Tabel & sumber daya")
        filters=QGridLayout()
        self.pass_filter=QComboBox(); self.pass_filter.addItems(("PRIMARY","COMPONENT"))
        self.mode_filter=QComboBox(); self.mode_filter.addItems(("WITH_HMAC","WITHOUT_HMAC"))
        self.axis_filter=QComboBox(); self.axis_filter.addItems(("PAYLOAD","VOLUME"))
        self.metric_filter=QComboBox(); self.metric_filter.addItems(("elapsed_ms","throughput_MBps","cpu_percent","rss_after_bytes","rss_delta_bytes"))
        self.record_filter=QComboBox(); self.record_filter.addItems(("100","1000","10000"))
        for i, (title, combo) in enumerate((("Pass",self.pass_filter),("Mode",self.mode_filter),("Sumbu",self.axis_filter),
                             ("Metrik",self.metric_filter),("Record",self.record_filter))):
            row, col = divmod(i, 3)
            filters.addWidget(label(title), row, col*2)
            filters.addWidget(combo, row, col*2+1)
            combo.currentTextChanged.connect(self.refresh_details)
        details.addLayout(filters)
        self.detail_layout=details
        details.addWidget(label("CPU NA/resolution-limited tidak berarti 0%; working-set endpoint/delta bukan peak RAM atau heap Python. COMPONENT dari fork terpisah dan tidak dijumlahkan ke PRIMARY.","subtle"))
        self.refresh_details()

    def refresh_details(self):
        selected=[r for r in self.archive.csv("performance-statistics.csv")
                  if r["pass"]==self.pass_filter.currentText() and r["mode"]==self.mode_filter.currentText()
                  and r["axis"]==self.axis_filter.currentText() and r["metric"]==self.metric_filter.currentText()
                  and (r["axis"]!="VOLUME" or r["record_count"]==self.record_filter.currentText())]
        self.visible_details=selected
        old=getattr(self,"detail_table",None)
        if old is not None:
            self.detail_layout.removeWidget(old); old.deleteLater()
        self.detail_table=table(("Skenario", "Komponen", "Payload", "Record", "Mean", "Sample SD", "n", "Satuan"),
            [(r["scenario_id"],r["component"],r["payload_bytes"] or "—",r["record_count"] or "—",
              "NA (resolusi)" if r["metric"]=="cpu_percent" and int(r["n"])<30 else r["mean"],
              "NA" if r["metric"]=="cpu_percent" and int(r["n"])<30 else r["sample_sd"],r["n"],r["unit"])
             for r in selected])
        self.detail_layout.addWidget(self.detail_table)


class DocumentationPage(QWidget):
    def __init__(self, archive=None, error=""):
        super().__init__()
        host,col,self.scroll=scroll_page("Research Documentation", "Ringkasan implementasi, metode, dan batasan penelitian")
        layout=QVBoxLayout(self); layout.setContentsMargins(0,0,0,0); layout.addWidget(host)
        tabs=QTabWidget(); self.tabs=tabs; col.addWidget(tabs)
        tabs.setStyleSheet("QTabBar::tab { padding: 8px 10px; }")
        pages=(
            ("Overview", "## Ruang lingkup\nPrototipe desktop untuk karakteristik keamanan empiris dan performa enkripsi data-at-rest LMS dengan OULAD. Tiga tabel sumber: studentInfo, studentAssessment, studentVle. Hasil penelitian berasal dari D07–D09 Python; demonstrasi Cryptography terpisah dari eksperimen."),
            ("Arsitektur", "## Skema hibrida\nRSA-KEM manual menghasilkan shared secret per sesi. KDF2-SHA256 manual dan derivasi berlabel menghasilkan subkunci AES-256 dan HMAC-SHA256 terpisah. AES-256 blok manual dipakai pada CTR manual; HMAC-SHA256 manual mengautentikasi IV, C, ciphertext dengan encoding tak ambigu. Receiver memeriksa tag sebelum AES decrypt."),
            ("Algoritma", "## Implementasi manual\nRSA: sampling 0 ≤ z < n, C = z^e mod n, lalu operasi privat CRT dengan blinding dan verifikasi. AES-256: ekspansi 60 word, 14 ronde SubBytes/ShiftRows/MixColumns/AddRoundKey; CTR mengenkripsi counter block, XOR keystream dengan plaintext, lalu menaikkan counter. SHA-256, KDF2, HMAC, dan IVManager diimplementasikan manual. Keacakan sistem, pembanding tag, GUI, dan visualisasi menggunakan utilitas/library; itu tidak menggantikan primitif manual."),
            ("Metode", "## Pengujian\nD07: correctness byte-per-byte, empat jenis tamper, avalanche kunci/IV, kontrol perubahan plaintext, Shannon entropy, dan validasi IV/counter. D08: PRIMARY waktu/throughput/CPU/working-set, COMPONENT terpisah; 30 warm-up dan 30 pengulangan terukur. HMAC dibanding baseline tanpa HMAC secara berpasangan. Rasio pertumbuhan 10× dibahas sebagai observasi, bukan pembuktian formal Θ(n·m)."),
            ("Batasan", "## Batas interpretasi\nAvalanche dan entropy bukan bukti keamanan formal. Correctness/tamper hanya untuk skenario diuji. Temuan High penggantian seluruh sesi RSA-KEM tetap terbuka, bersama replay, C=0, side-channel, dan IV lintas restart. CPU operasi pendek dapat NA karena resolusi; working-set endpoint/delta bukan peak RAM. Variasi waktu sebagian skenario tinggi. ISO/IEC 18033-2:2006 Clause 11.5 belum diverifikasi langsung dari teks lengkap; tidak ada klaim sertifikasi/produksi."),
            ("Referensi", "## Sumber yang dipakai\n- Dokumentasi proyek: `docs/development-07/stage-a/methodology.md`, `docs/development-09/complexity-analysis.md`, `scope-and-limitations.md`, `chart-index.md`.\n- NIST FIPS 197 (AES-256 KAT), NIST SP 800-38A (CTR), RFC 4231 (HMAC KAT), RFC 9690 Appendix A (rumus RSA-KEM terbuka).\n- ISO/IEC 18033-2:2006 hanya preview lokal; Clause 11.5 belum dapat diverifikasi langsung. RFC 9690 CMS memakai KDF3, sedangkan profil penelitian mempertahankan KDF2; tidak diklaim interoperabel CMS."),
        )
        self.browsers=[]
        for title, markdown in pages:
            browser=QTextBrowser(); browser.setOpenExternalLinks(False); browser.setMarkdown(markdown)
            browser.setStyleSheet("QTextBrowser { background: #ffffff; color: #173448; border: 1px solid #e1e9ed; padding: 12px; }")
            browser.setMinimumHeight(400)
            tabs.addTab(browser,title); self.browsers.append(browser)
        if archive is None:
            col.addWidget(label("Hasil D09 tidak terverifikasi: " + error,"subtle"))
