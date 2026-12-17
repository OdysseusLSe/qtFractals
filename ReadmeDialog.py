# python
#
# This file is part of the qtFractals distribution
# (https://github.com/OdysseusLSe/qtFractals).
# Copyright (c) 2026 Lavrentios Servissoglou.
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the Apache 2.0 license as published.
#
# This program is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
#
# You should have received a copy of the Apache 2.0 license
# along with this program.
# If not, see <http://www.apache.org/licenses/LICENSE-2.0>.
#

from PySide6.QtCore import QFile, QFileInfo, QIODevice, QUrl
from PySide6.QtWidgets import (
    QDialog,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
)

from Logging import Logging


#
# -----------------------------------------------
#

class ReadmeDialog(QDialog):

    def __init__(self, readme_file: QFile, parent=None):
        super().__init__(parent)
        self.log = Logging("ReadmeDialog")
        self.log.entry("__init__(readme_file, parent)")

        self.setWindowTitle("README / Documentation")
        self.resize(800, 650)

        layout = QVBoxLayout(self)

        self.browser = QTextBrowser()
        self.browser.setOpenExternalLinks(True)
        layout.addWidget(self.browser)

        btn_close = QPushButton("Close")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close)

        if readme_file.open(QIODevice.ReadOnly | QIODevice.Text):
            byte_array = readme_file.readAll()
            readme = byte_array.data().decode("utf-8")
            readme_file.close()
        else:
            log = f"Loading 'README.html' file: {readme_file.errorString()}!"
            self.log.error(log)
            self.log.exit("__init__")
            return

        # Map base URL of the internal document to the virtual qrc:/ directory.
        file_info = QFileInfo(readme_file.fileName())
        qrc_dir = file_info.path()
        base_url = QUrl("qrc" + qrc_dir + "/")

        self.browser.document().setBaseUrl(base_url)
        self.browser.setHtml(readme)

        self.log.exit("__init__")
