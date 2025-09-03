from __future__ import annotations

import sys
from pathlib import Path
from typing import List, Dict, Any

from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QPushButton,
    QFileDialog,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QMessageBox,
)

from .logic import analyze_and_preview, apply_changes, load_settings


class InboxTool(QWidget):
    """Main application window."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("SPA Inbox Tool")
        layout = QVBoxLayout(self)

        self.btn_run = QPushButton("Analyse starten")
        self.btn_run.clicked.connect(self.run_analysis)
        layout.addWidget(self.btn_run)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(
            ["Alter Name", "Neuer Name", "Neuer Pfad", "Kommentar"]
        )
        layout.addWidget(self.table)

        self.btn_apply = QPushButton("Ausführen")
        self.btn_apply.clicked.connect(self.apply_actions)
        layout.addWidget(self.btn_apply)

        self.comment_box = QTextEdit()
        self.comment_box.setReadOnly(True)
        layout.addWidget(self.comment_box)

        self.settings = load_settings()
        self.preview_data: List[Dict[str, Any]] = []

    # --- Slots -------------------------------------------------------------
    def run_analysis(self) -> None:
        inbox = QFileDialog.getExistingDirectory(
            self, "Inbox wählen", self.settings.get("inbox", str(Path.home()))
        )
        if not inbox:
            return
        try:
            preview = analyze_and_preview(inbox, self.settings)
        except Exception as exc:  # pragma: no cover - runtime issue
            QMessageBox.critical(self, "Fehler", str(exc))
            return

        self.table.setRowCount(len(preview))
        self.comment_box.clear()
        for row, item in enumerate(preview):
            self.table.setItem(row, 0, QTableWidgetItem(item["old_name"]))
            self.table.setItem(row, 1, QTableWidgetItem(item["new_name"]))
            self.table.setItem(row, 2, QTableWidgetItem(item["new_path"]))
            self.table.setItem(row, 3, QTableWidgetItem(item.get("comment", "")))
            if item.get("comment"):
                self.comment_box.append(item["comment"])
        self.preview_data = preview

    def apply_actions(self) -> None:
        if not self.preview_data:
            QMessageBox.warning(self, "Hinweis", "Keine Vorschau vorhanden.")
            return
        try:
            apply_changes(self.preview_data)
        except Exception as exc:  # pragma: no cover - runtime issue
            QMessageBox.critical(self, "Fehler", str(exc))
            return
        QMessageBox.information(self, "Fertig", "Umbenennen & Verschieben abgeschlossen.")
        self.preview_data = []
        self.table.setRowCount(0)


def main() -> int:
    app = QApplication(sys.argv)
    win = InboxTool()
    win.resize(800, 600)
    win.show()
    return app.exec()


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
