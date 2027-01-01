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

import importlib.util
import os
import sys


def get_pyi_splash():
    if "_PYI_SPLASH_IPC" in os.environ and importlib.util.find_spec("pyi_splash"):
        import pyi_splash
        if pyi_splash.is_alive():
            return pyi_splash
    return None


splash = get_pyi_splash()
if splash:
    splash.update_text("Loading application ...")

import argparse
import copy
import json
import math
import platform
import time

import logging as pylog
import multiprocessing as mp
import pprint as pp

from platformdirs import user_data_path, user_log_path

from PySide6.QtCore import (
    QEvent,
    QFile,
    QIODevice,
    QJsonDocument,
    QLocale,
    Qt,
    QTextStream
)
from PySide6.QtGui import (
    QAction,
    QColor,
    QDoubleValidator,
    QFontDatabase,
    QIcon,
    QImage,
    QIntValidator,
    QKeySequence,
    QPixmap
)
from PySide6 import QtWidgets
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QColorDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGraphicsOpacityEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QStatusBar,
    QStyledItemDelegate,
    QTabWidget,
    QToolBar,
    QVBoxLayout,
    QWidget
)

from FractalFrame import FractalFrame
from FractalHistory import FractalHistory
from FractalVideo import FractalVideo
from FractalWindow import FractalWindow
from Logging import Logging
from ReadmeDialog import ReadmeDialog

import resources_rc

APP_NAME    = "qtFractals"
APP_VERSION = "v20270101.1"
APP_L_ICON  = ""
APP_M_ICON  = ":/ui/icon.icns"
APP_W_ICON  = ":/ui/icon.ico"
OS_NAME     = platform.system()


#
# -----------------------------------------------
#

class MainWindow(QMainWindow):

    def __init__(self, path_2_icon):
        QMainWindow.__init__(self)
        self.log = Logging("MainWindow")

        self.log.write(f"--- {APP_NAME} {APP_VERSION} ---")
        self.log.entry(f"__init__('{path_2_icon}')")

        try:
            self.setWindowIcon(QIcon(path_2_icon))
        except Exception:
            self.status_lbl.setText("Cannot load window icon!")
            self.log.warning("Cannot load window icon!")

        # Defaults for color scheme / theme / ...
        self.theme_userdefined = False
        hints = app.styleHints()
        hints.colorSchemeChanged.connect(self.theme_changed_by_os)
        self.toggle_theme(True)

        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        # Flags for ending application and if fractal window is visible
        self.end_application = False
        self.is_fw_visible   = False

        # Initiate status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_lbl = QLabel("Ready")
        self.status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_bar.addWidget(self.status_lbl, 1)
        QApplication.instance().installEventFilter(self)

        # Build the menu bar with all the menus and actions
        self.define_actions()

        # Set default values for fractal area, drawing dimensions, iteration
        # limit, and color palette
        self.set_default_values()

        # Build the main window with all the tabs and widgets
        self.build_main_window()

        # Build fractal window which shows calculated sets
        self.fractal_window()

        # Load existing history or start new history
        self.history_list = []
        self.fh = FractalHistory(APP_NAME, "history.json")
        self.history_list = self.fh.load_history()
        if len(self.history_list) == 0:
            self.history_index = -1
        else:
            self.history_index = len(self.history_list) - 1
        self.log.write(f"self.history_list=\n{pp.pformat(self.history_list)}")

        self.log.exit("__init__")

    #
    # -----------------------------------------------
    #

    def build_main_window(self):
        self.log.entry("build_main_window()")

        main_container = QWidget()
        main_layout    = QVBoxLayout()

        self.tabs = QTabWidget()
        self.tabs.setTabPosition(QTabWidget.TabPosition.West)
        self.tabs.setMovable(True)

        # Title of the main window
        self.setWindowTitle(APP_NAME)
        self.setWindowFlag(Qt.WindowMaximizeButtonHint, False)

        parameter_layout = QGridLayout()
        self.main_tab(parameter_layout)
        parameter_container = QWidget()
        parameter_container.setObjectName("tabMain")
        parameter_container.setLayout(parameter_layout)
        self.tabs.addTab(parameter_container, "Main")

        video_layout = QVBoxLayout()
        self.video_tab(video_layout)
        video_container = QWidget()
        video_container.setObjectName("tabVideo")
        video_container.setLayout(video_layout)
        self.tabs.addTab(video_container, "Video")

        new_cp_layout = QVBoxLayout()
        self.new_cp_tab(new_cp_layout)
        new_cp_container = QWidget()
        new_cp_container.setObjectName("tabNCP")
        new_cp_container.setLayout(new_cp_layout)
        self.tabs.addTab(new_cp_container, "New color palette")

        parameter_container.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        video_container.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        new_cp_container.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        main_layout.addWidget(self.tabs)

        # Progress bar
        self.progress_bar = QtWidgets.QProgressBar(self)
        self.progress_bar.setRange(0, self.const_draw_dim['height'])
        self.progress_bar.setValue(0)
        main_layout.addWidget(self.progress_bar)

        main_container.setLayout(main_layout)

        self.setCentralWidget(main_container)

        self.adjustSize()
        self.setMaximumSize(self.sizeHint())

        self.log.exit("build_main_window")

    #
    # -----------------------------------------------
    #

    def calculation_closing(self, thumbnail, calc_time):
        self.log.entry(f"calculation_closing(thumbnail,{calc_time})")

        status = f"Process time: {calc_time} seconds"
        self.status_lbl.setText(status)

        thumbnail_name = f"{time.time()}.png"

        new_history_element = self.fw.build_history_element(thumbnail_name, calc_time)
        log_string = pp.pformat(new_history_element)
        self.log.write(f"new_history_element=\n{log_string}")

        if not self.repetition:

            self.history_list.append(new_history_element)
            log_string = pp.pformat(self.history_list)
            self.log.write(f"self.history_list=\n{log_string}")
            self.fh.save_history(self.history_list, thumbnail, thumbnail_name)

            if len(self.history_list) == 0:
                self.history_index = -1
            else:
                self.history_index = len(self.history_list) - 1

        self.repetition = False

        self.fractal_calculation = False
        self.enable_widgets()

        self.log.exit("calculation_closing")

    #
    # -----------------------------------------------
    #

    def closeEvent(self, event):
        self.log.entry("closeEvent(event)")

        self.end_app()
        if not self.end_application:
            event.ignore()

        self.log.exit("closeEvent")

    #
    # -----------------------------------------------
    # User changed color palette. This triggers immediately a new calculation.
    # -----------------------------------------------
    #

    def cp_text_changed(self, text):
        self.log.entry(f"cp_text_changed({text})")

        for element in self.cp_list:
            if text == element['name']:
                self.cp = element
        self.log.write(f"self.cp=\n{pp.pformat(self.cp)}")
        self.fw.set_parameters(
            self.frac_area,
            self.draw_dim,
            self.iter_lim,
            self.cp,
            self.current_frac_set,
            self.julia_c
        )

        self.log.exit("cp_text_changed")

    #
    # -----------------------------------------------
    #

    def dd_text_changed(self, text):
        self.log.entry(f"dd_text_changed(text='{text}')")

        if text == self.sel_draw_dim['User']:
            self.log.exit("dd_text_changed")
            return

        if text == self.sel_draw_dim['HD']:
            self.x_dim_spin.setValue(1280)
            self.y_dim_spin.setValue(720)
        elif text == self.sel_draw_dim['Full HD']:
            self.x_dim_spin.setValue(1920)
            self.y_dim_spin.setValue(1080)
        elif text == self.sel_draw_dim['Full QHD']:
            self.x_dim_spin.setValue(2560)
            self.y_dim_spin.setValue(1440)
        elif text == self.sel_draw_dim['Ultra-Wide WQHD']:
            self.x_dim_spin.setValue(3440)
            self.y_dim_spin.setValue(1440)
        elif text == self.sel_draw_dim['4K Ultra HD']:
            self.x_dim_spin.setValue(3840)
            self.y_dim_spin.setValue(2160)
        elif text == self.sel_draw_dim['8K Ultra HD']:
            self.x_dim_spin.setValue(7680)
            self.y_dim_spin.setValue(4320)

        self.log.exit("dd_text_changed")

    #
    # -----------------------------------------------
    #

    def define_actions(self):
        self.log.entry("define_actions()")

        self.status_lbl.setText("Ready")

        # Create menu bar
        menu_bar = self.menuBar()

        # Create the "File" menu
        file_menu = QMenu("&File", self)
        menu_bar.addMenu(file_menu)

        # Create the "Save" action
        self.save_action = QAction(
            QIcon(":/ui/disk-black.png"), "&Save", self
        )
        self.save_action.setShortcut(QKeySequence("Ctrl+S"))
        self.save_action.setStatusTip("Save image")
        self.save_action.triggered.connect(self.save_image)
        file_menu.addAction(self.save_action)

        # Create the "Quit" action
        self.quit_action = QAction(
            QIcon(":/ui/switch.png"), "&Quit", self
        )
        self.quit_action.setShortcut(QKeySequence("Ctrl+Q"))
        self.quit_action.setStatusTip("Quit qtFractals")
        self.quit_action.triggered.connect(self.end_app)
        file_menu.addAction(self.quit_action)

        # Create the "Tab" menu
        tabs_menu = QMenu("&Tab", self)
        menu_bar.addMenu(tabs_menu)

        # Create the "Main" action
        self.main_action = QAction(
            QIcon(":/ui/home.png"), "&Main tab", self
        )
        self.main_action.setShortcut(QKeySequence("Ctrl+Shift+M"))
        self.main_action.setStatusTip("Main tab")
        self.main_action.triggered.connect(
            lambda: self.tabs.setCurrentIndex(0)
        )
        tabs_menu.addAction(self.main_action)

        # Create the "Video" action
        self.video_action = QAction(
            QIcon(":/ui/film.png"), "&Video tab", self
        )
        self.video_action.setShortcut(QKeySequence("Ctrl+Shift+V"))
        self.video_action.setStatusTip("Video tab")
        self.video_action.triggered.connect(
            lambda: self.tabs.setCurrentIndex(1)
        )
        tabs_menu.addAction(self.video_action)

        # Create the "New color palette" action
        self.ncp_action = QAction(
            QIcon(":/ui/color.png"), "&New color palette tab", self
        )
        self.ncp_action.setShortcut(QKeySequence("Ctrl+Shift+N"))
        self.ncp_action.setStatusTip("New color palette tab")
        self.ncp_action.triggered.connect(
            lambda: self.tabs.setCurrentIndex(2)
        )
        tabs_menu.addAction(self.ncp_action)

        # Create the "Misc" menu
        misc_menu = QMenu("&Misc", self)
        menu_bar.addMenu(misc_menu)

        # Create the "Show history" action
        self.sh_action = QAction(
            QIcon(":/ui/database.png"), "Show &history", self
        )
        self.sh_action.setShortcut(QKeySequence("Ctrl+Shift+H"))
        self.sh_action.setStatusTip("Show history")
        self.sh_action.triggered.connect(self.show_history)
        misc_menu.addAction(self.sh_action)

        # Create the "Show/Hide fractal window" action
        self.shfw_action = QAction(
            QIcon(":/ui/fractal.png"), "Show/Hide &Fractal Window", self
        )
        self.shfw_action.setShortcut(QKeySequence("Ctrl+Shift+F"))
        self.shfw_action.setStatusTip("Show/Hide Fractal Window")
        self.shfw_action.triggered.connect(self.toggle_fractal_window)
        misc_menu.addAction(self.shfw_action)

        # Create the "Toggle theme" action
        self.tt_action = QAction(
            QIcon(":/ui/light_dark.png"), "Toggle &theme", self
        )
        self.tt_action.setShortcut(QKeySequence("Ctrl+Shift+T"))
        self.tt_action.setStatusTip("Toggle theme")
        self.tt_action.triggered.connect(self.toggle_theme)
        misc_menu.addAction(self.tt_action)

        # Create the "Help" menu
        help_menu = QMenu("&Help", self)
        menu_bar.addMenu(help_menu)

        # Create the "Read me" action
        self.read_action = QAction(
            QIcon(":/ui/information.png"), "&Readme", self
        )
        self.read_action.setShortcut(QKeySequence("Ctrl+Shift+R"))
        self.read_action.setStatusTip("Show Readme")
        self.read_action.triggered.connect(self.show_readme)
        help_menu.addAction(self.read_action)

        # Create tool bar

        tool_bar = QToolBar("toolBar")
        tool_bar.setToolButtonStyle(Qt.ToolButtonIconOnly)
        tool_bar.setMovable(False)
        self.addToolBar(tool_bar)

        # Tabs action
        tool_bar.addAction(self.main_action)
        tool_bar.addAction(self.video_action)
        tool_bar.addAction(self.ncp_action)

        tool_bar.addSeparator()
        tool_bar.addSeparator()

        # File action
        tool_bar.addAction(self.save_action)

        tool_bar.addSeparator()
        tool_bar.addSeparator()

        # Misc action
        tool_bar.addAction(self.sh_action)
        tool_bar.addAction(self.shfw_action)
        tool_bar.addAction(self.tt_action)

        tool_bar.addSeparator()
        tool_bar.addSeparator()

        # Help action
        tool_bar.addAction(self.read_action)

        tool_bar.addSeparator()

        spacer = QWidget()
        spacer.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred)
        tool_bar.addWidget(spacer)

        # File/qtFractals action
        tool_bar.addAction(self.quit_action)

        self.log.exit("define_actions")

    #
    # -----------------------------------------------
    #

    def enable_widgets(self, flag=True):
        self.log.entry(f"enable_widgets(flag={flag})")

        self.btn_back.setEnabled(flag)
        self.btn_forward.setEnabled(flag)

        self.rp_edit.setEnabled(flag)
        self.ip_edit.setEnabled(flag)
        self.width_edit.setEnabled(flag)
        self.height_edit.setEnabled(flag)

        self.x_dim_spin.setEnabled(flag)
        self.y_dim_spin.setEnabled(flag)

        self.dd_combo.setEnabled(flag)

        self.iter_lim_spin.setEnabled(flag)

        self.cp_combo.setEnabled(flag)

        self.reset_pbtn.setEnabled(flag)
        self.start_pbtn.setEnabled(flag)

        self.reset_vbtn.setEnabled(flag)
        self.start_vbtn.setEnabled(flag)

        # self.toggle_btn.setEnabled(flag)

        self.log.exit("enable_widgets")

    #
    # -----------------------------------------------
    #

    def end_app(self):
        self.log.entry("end_app()")

        if not self.end_application:

            end_app_dlg = QMessageBox(self)
            end_app_dlg.setWindowTitle("Quit the application")
            end_app_dlg.setText("Quit the application?")
            end_app_dlg.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
            end_app_dlg.setIcon(QMessageBox.Question)
            button = end_app_dlg.exec()

            if button == QMessageBox.No:
                self.end_application = False
                self.log.exit("end_app")
                return False

        self.end_application = True

        self.log.exit("end_app")
        app.quit()

    #
    # -----------------------------------------------
    #

    def eventFilter(self, watched, event):
        self.log.entry("eventFilter(watched, event)")

        if event.type() == QEvent.Type.StatusTip:
            self.status_lbl.setText(event.tip())
            self.log.exit("eventFilter")
            return True

        self.log.exit("eventFilter")
        return super().eventFilter(watched, event)

    #
    # -----------------------------------------------
    # Create separate fractal window
    # -----------------------------------------------
    #

    def fractal_window(self):
        self.log.entry("fractal_window")

        self.fw = FractalWindow(
            self.const_frac_area,
            self.const_draw_dim,
            self.const_iter_lim,
            self.cp,
            self.current_frac_set,
            self.julia_c
        )
        self.fw.setMinimumSize(self.draw_dim['width'], self.draw_dim['height'])

        self.fw.closing.connect(self.calculation_closing)

        # Connect the progress signal from the FractalWindow to the
        # 'update_progress' method.
        self.fw.progress.connect(self.update_progress)

        self.fw.show()
        self.is_fw_visible = True

        self.log.exit("fractal_window")

    #
    # -----------------------------------------------
    # Load color palettes (for more details see FractalWorker.py)
    # -----------------------------------------------
    #

    def load_builtin_cps(self):
        self.log.entry("load_builtin_cps()")

        self.cp_list = []
        file = QFile(":/ui/color_palettes.json")

        if file.open(QIODevice.ReadOnly | QIODevice.Text):
            cp_file_data = file.readAll()
            file.close()
            json_doc = QJsonDocument.fromJson(cp_file_data)
            self.cp_list = json_doc.toVariant()
        else:
            self.log.error(f"Loading color palettes: {file.errorString()}!")
            self.log.exit("load_builtin_cps")
            return None

        self.log.write(f"self.cp_list=\n{pp.pformat(self.cp_list)}")

        # Filter default color palette
        for cp in self.cp_list:
            if cp['name'] == "Fire & Ice":
                self.log.exit("load_builtin_cps")
                self.save_color_palettes()
                return cp

        self.log.exit("load_builtin_cps")
        return None

    #
    # -----------------------------------------------
    #

    def load_color_palettes(self):
        self.log.entry("load_color_palettes()")

        self.cp_list = []
        try:
            with open(self.cps_file_name, 'r', encoding="utf-8") as f:
                self.cp_list = json.load(f)
        except BaseException as error:
            self.log.warning(f"Warning ({error}) with loading color palettes!")
            return None
        self.log.write(f"self.cp_list=\n{pp.pformat(self.cp_list)}")

        # Filter default color palette.
        for cp in self.cp_list:
            if cp['name'] == "Fire & Ice":
                self.log.exit("oad_color_palettes")
                return cp

        # Default color palette not found!
        self.log.exit("load_color_palettes")
        return None

    #
    # -----------------------------------------------
    #

    def main_tab(self, tab_layout):
        self.log.entry("main_tab(tab_layout)")

        # Space within the grid layout
        tab_layout.setHorizontalSpacing(10)
        tab_layout.setVerticalSpacing(10)

        row = 0

        # ----------------------------------------------------------------------

        def back():
            self.log.entry("back()")

            if self.history_index == -1:
                self.log.exit("back")
                return

            self.repetition = True
            self.repeat_item(self.history_index)
            if self.history_index > 0:
                self.history_index -= 1

            self.log.exit("back")

        def create_line():
            line = QFrame()
            line.setFrameShape(QFrame.Shape.HLine)
            line.setStyleSheet("QFrame {height: 1px;}")
            return line

        def double_validator(bottom, top, decimals=15, parent=None):
            validator = QDoubleValidator(bottom, top, decimals, parent)
            # Enforces dot (.) not comma (,)
            validator.setLocale(QLocale.c())
            # Prevent 4,0E+00
            validator.setNotation(QDoubleValidator.Notation.StandardNotation)
            return validator

        def forward():
            self.log.entry("forward()")

            if self.history_index == -1 or self.history_index == len(self.history_list) - 1:
                self.log.exit("forward")
                return

            self.history_index += 1
            self.repetition = True
            self.repeat_item(self.history_index)

            self.log.exit("forward")

        def show_index_color():
            self.log.entry("show_index_color()")

            on  = 1.0
            off = 0.2

            ratio_diff = abs(self.c_ratio - self.d_ratio)
            self.log.write(f"ratio_diff={ratio_diff}")

            if ratio_diff > 0.5:
                effect = QGraphicsOpacityEffect(self.index_lbl[0])
                effect.setOpacity(off)
                self.index_lbl[0].setGraphicsEffect(effect)
                effect = QGraphicsOpacityEffect(self.index_lbl[1])
                effect.setOpacity(off)
                self.index_lbl[1].setGraphicsEffect(effect)
                effect = QGraphicsOpacityEffect(self.index_lbl[2])
                effect.setOpacity(off)
                self.index_lbl[2].setGraphicsEffect(effect)
                effect = QGraphicsOpacityEffect(self.index_lbl[3])
                effect.setOpacity(on)
                self.index_lbl[3].setGraphicsEffect(effect)
                self.log.write("Ratio differences are red!")
            elif ratio_diff > 0.25:
                effect = QGraphicsOpacityEffect(self.index_lbl[0])
                effect.setOpacity(off)
                self.index_lbl[0].setGraphicsEffect(effect)
                effect = QGraphicsOpacityEffect(self.index_lbl[1])
                effect.setOpacity(off)
                self.index_lbl[1].setGraphicsEffect(effect)
                effect = QGraphicsOpacityEffect(self.index_lbl[2])
                effect.setOpacity(on)
                self.index_lbl[2].setGraphicsEffect(effect)
                effect = QGraphicsOpacityEffect(self.index_lbl[3])
                effect.setOpacity(off)
                self.index_lbl[3].setGraphicsEffect(effect)
                self.log.write("Ratio differences are orange!")
            elif ratio_diff > 0.1:
                effect = QGraphicsOpacityEffect(self.index_lbl[0])
                effect.setOpacity(off)
                self.index_lbl[0].setGraphicsEffect(effect)
                effect = QGraphicsOpacityEffect(self.index_lbl[1])
                effect.setOpacity(on)
                self.index_lbl[1].setGraphicsEffect(effect)
                effect = QGraphicsOpacityEffect(self.index_lbl[2])
                effect.setOpacity(off)
                self.index_lbl[2].setGraphicsEffect(effect)
                effect = QGraphicsOpacityEffect(self.index_lbl[3])
                effect.setOpacity(off)
                self.index_lbl[3].setGraphicsEffect(effect)
                self.log.write("Ratio differences are yellow!")
            else:
                effect = QGraphicsOpacityEffect(self.index_lbl[0])
                effect.setOpacity(on)
                self.index_lbl[0].setGraphicsEffect(effect)
                effect = QGraphicsOpacityEffect(self.index_lbl[1])
                effect.setOpacity(off)
                self.index_lbl[1].setGraphicsEffect(effect)
                effect = QGraphicsOpacityEffect(self.index_lbl[2])
                effect.setOpacity(off)
                self.index_lbl[2].setGraphicsEffect(effect)
                effect = QGraphicsOpacityEffect(self.index_lbl[3])
                effect.setOpacity(off)
                self.index_lbl[3].setGraphicsEffect(effect)
                self.log.write("Ratio differences are green!")

            self.log.exit("show_index_color")

        def update_complex_ratio(text):
            self.log.entry(f"update_complex_ratio(text={text})")

            try:
                w = float(self.width_edit.text().strip())
                h = float(self.height_edit.text().strip())

            except ValueError:
                self.status_lbl.setText("Invalid area dimensions!")
                self.log.warning("Invalid area dimensions!")
                self.log.exit("update_complex_ratio")
                return

            self.c_ratio = w / h
            ratio = f"{self.c_ratio:.2f}:1"
            self.log.write(f"self.c_ratio,ratio={self.c_ratio},{ratio}")

            show_index_color()

            new_text  = f"Ratio (Width,Height) of complex area is {ratio}"
            self.complex_ratio.setText(new_text)

            self.log.exit("update_complex_ratio")

        def update_draw_ratio(value):
            self.log.entry(f"update_draw_ratio(value={value})")

            count = self.dd_combo.count()

            x_dim = self.x_dim_spin.value()
            y_dim = self.y_dim_spin.value()

            self.d_ratio = x_dim / y_dim
            ratio = f"[{self.d_ratio:.2f}:1]"
            self.log.write(f"self.d_ratio,ratio={self.d_ratio},{ratio}")

            show_index_color()

            self.sel_draw_dim['User'] = f"{x_dim} x {y_dim}"
            self.sel_draw_dim['User'] += f" {ratio} (User specific)"
            self.dd_combo.setItemText(count-1, self.sel_draw_dim['User'])
            self.dd_combo.setCurrentIndex(count-1)

            self.log.exit("update_draw_ratio")

        # ----------------------------------------------------------------------

        # Go back in the fractal history.
        self.btn_back = QPushButton("<<")
        self.btn_back.pressed.connect(back)
        self.btn_back.setStyleSheet("padding: 2px 5px;")
        tab_layout.addWidget(
            self.btn_back, row, 0, 1, 1,
            Qt.AlignmentFlag.AlignLeft
        )

        label = QLabel("<b>History</b>", self)
        tab_layout.addWidget(
            label, row, 1, 1, 2,
            Qt.AlignmentFlag.AlignHCenter
        )

        # Go forward in the fractal history.
        self.btn_forward = QPushButton(">>")
        self.btn_forward.pressed.connect(forward)
        self.btn_forward.setStyleSheet("padding: 2px 5px;")
        tab_layout.addWidget(
            self.btn_forward, row, 3, 1, 1,
            Qt.AlignmentFlag.AlignRight
        )

        row = row + 1

        tab_layout.addWidget(create_line(), row, 0, 1, 4)

        row = row + 1

        label = QLabel("<b>Complex parameters</b>:", self)
        tab_layout.addWidget(
            label, row, 1, 1, 2,
            Qt.AlignmentFlag.AlignHCenter
        )

        row = row + 1

        param_layout = QFormLayout()

        bottom = self.frac_area['r_origin']
        top    = self.frac_area['r_origin'] + self.frac_area['r_width']
        self.rp_edit = QLineEdit(self)
        self.rp_edit.setText(str(self.const_frac_area['r_origin']))
        self.rp_edit.setValidator(double_validator(bottom, top, 15))
        param_layout.addRow(
            "<b>Origin of real part</b>:",
            self.rp_edit
        )

        bottom = self.frac_area['i_origin']
        top    = self.frac_area['i_origin'] + self.frac_area['i_height']
        self.ip_edit = QLineEdit(self)
        self.ip_edit.setText(str(self.const_frac_area['i_origin']))
        self.ip_edit.setValidator(double_validator(bottom, top, 15))
        param_layout.addRow(
            "<b>Origin of imag. part</b>:",
            self.ip_edit
        )

        bottom = 0.00000000001
        top    = self.frac_area['r_width']
        self.width_edit = QLineEdit(self)
        self.width_edit.setText(str(self.const_frac_area['r_width']))
        self.width_edit.setValidator(double_validator(bottom, top, 15))
        self.width_edit.textChanged.connect(update_complex_ratio)
        param_layout.addRow(
            "<b>Width</b>:",
            self.width_edit
        )

        bottom = 0.00000000001
        top    = self.frac_area['i_height']
        self.height_edit = QLineEdit(self)
        self.height_edit.setText(str(self.const_frac_area['i_height']))
        self.height_edit.setValidator(double_validator(bottom, top, 15))
        self.height_edit.textChanged.connect(update_complex_ratio)
        param_layout.addRow(
            "<b>Height</b>:",
            self.height_edit
        )

        tab_layout.addLayout(param_layout, row, 0, 4, 4)

        row = row + 4

        text = "Ratio (Width,Height) of complex area is 1.78:1"
        self.complex_ratio = QLabel(text, self)
        tab_layout.addWidget(self.complex_ratio, row, 0, 1, 4, Qt.AlignHCenter)

        row = row + 1

        tab_layout.addWidget(create_line(), row, 0, 1, 4)

        row = row + 1

        label = QLabel("<b>Resolution</b>:", self)
        tab_layout.addWidget(
            label, row, 0, 1, 4,
            Qt.AlignmentFlag.AlignHCenter
        )

        row = row + 1

        label = QLabel("<b>x-Dim</b>:", self)
        tab_layout.addWidget(label, row, 0)

        self.x_dim_spin = QSpinBox()
        self.x_dim_spin.setRange(500, 10000)
        self.x_dim_spin.setSingleStep(1)
        self.x_dim_spin.valueChanged.connect(update_draw_ratio)
        tab_layout.addWidget(
            self.x_dim_spin,
            row,
            1,
            Qt.AlignmentFlag.AlignHCenter
        )

        label = QLabel("<b>y-Dim</b>:", self)
        tab_layout.addWidget(label, row, 2, Qt.AlignmentFlag.AlignRight)

        self.y_dim_spin = QSpinBox()
        self.y_dim_spin.setRange(500, 10000)
        self.y_dim_spin.setSingleStep(1)
        self.y_dim_spin.valueChanged.connect(update_draw_ratio)
        tab_layout.addWidget(
            self.y_dim_spin,
            row,
            3,
            Qt.AlignmentFlag.AlignHCenter
        )

        row = row + 1

        # Build combo box for drawing dimensions
        self.dd_combo = QComboBox()
        for value in self.sel_draw_dim.values():
            self.dd_combo.addItem(value)
        self.dd_combo.currentTextChanged.connect(self.dd_text_changed)
        self.dd_combo.setCurrentIndex(0)
        tab_layout.addWidget(self.dd_combo, row, 0, 1, 4)
        self.dd_combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.dd_combo.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.dd_combo.setItemDelegate(QStyledItemDelegate(self.dd_combo))

        row = row + 1

        tab_layout.addWidget(create_line(), row, 0, 1, 4)

        row = row + 1

        # Build ratio index

        label = QLabel("<b>Ratio index</b>:", self)
        tab_layout.addWidget(label, row, 0, 1, 2, Qt.AlignmentFlag.AlignLeft)

        index_line = QHBoxLayout()
        i = 0
        self.index_lbl = []
        for color in ["green", "yellow", "orange", "red"]:
            self.index_lbl.append(QLabel("  "))
            self.index_lbl[i].setAttribute(Qt.WA_TransparentForMouseEvents)
            self.index_lbl[i].setStyleSheet(
                f"background-color: {color};" "border: 0px;"
            )
            index_line.addWidget(self.index_lbl[i])
            i += 1

        tab_layout.addLayout(index_line, row, 2, 1, 2)

        update_complex_ratio("")
        update_draw_ratio(0)
        show_index_color()

        row = row + 1

        tab_layout.addWidget(create_line(), row, 0, 1, 4)

        row = row + 1

        label = QLabel("<b>Iteration limit</b>:", self)
        tab_layout.addWidget(label, row, 0, 1, 2)

        self.iter_lim_spin = QSpinBox()
        self.iter_lim_spin.setRange(100, 10000)
        self.iter_lim_spin.setValue(self.const_iter_lim)
        tab_layout.addWidget(self.iter_lim_spin, row, 2, 1, 2)

        row = row + 1

        label = QLabel("<b>Color palette</b>:", self)
        tab_layout.addWidget(label, row, 0, 1, 2)

        # Build combo box for color palettes
        self.cp_combo = QComboBox()
        for element in self.cp_list:
            self.cp_combo.addItem(element['name'])
            if element['name'] == self.cp['name']:
                self.cp_combo.setCurrentText(element['name'])
        self.cp_combo.currentTextChanged.connect(self.cp_text_changed)
        tab_layout.addWidget(self.cp_combo, row, 2, 1, 2)
        self.cp_combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.cp_combo.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.cp_combo.setItemDelegate(QStyledItemDelegate(self.cp_combo))

        row = row + 1

        tab_layout.addWidget(create_line(), row, 0, 1, 4)

        row = row + 1

        # Indicator if Mandelbrot set or Julia set is active
        # (default: Mandelbrot set).

        self.mandel_lbl = QLabel("Mandelbrot")
        self.mandel_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.mandel_lbl.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.mandel_lbl.setStyleSheet(
            "font-weight: bold;"
            "outline: none; border: none;"
            "padding: 5px;"
            "background-color: green;"
            "color: white"
        )
        tab_layout.addWidget(self.mandel_lbl, row, 0, 1, 2)

        self.julia_lbl = QLabel("Julia")
        self.julia_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.julia_lbl.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.julia_lbl.setStyleSheet(
            "font-weight: bold;"
            "outline: none; border: none;"
            "padding: 5px;"
            "background-color: red;"
            "color: white"
        )
        tab_layout.addWidget(self.julia_lbl, row, 2, 1, 2)

        row = row + 1

        tab_layout.addWidget(create_line(), row, 0, 1, 4)

        row = row + 1

        btn_layout = QHBoxLayout()

        # "Reset" button
        self.reset_pbtn = QPushButton(QIcon(":/ui/reset.png"), "Reset")
        self.reset_pbtn.clicked.connect(self.reset)
        self.reset_pbtn.setToolTip("Reset to default values and start calculation")
        btn_layout.addWidget(self.reset_pbtn, alignment=Qt.AlignLeft)

        # "Stop" button
        self.stop_pbtn = QPushButton(QIcon(":/ui/stop.png"), "Stop")
        self.stop_pbtn.clicked.connect(self.stop)
        self.stop_pbtn.setToolTip("Stop the current calculation")
        btn_layout.addWidget(self.stop_pbtn, alignment=Qt.AlignCenter)

        # "Start" button
        self.start_pbtn = QPushButton(QIcon(":/ui/start.png"), "Start")
        self.start_pbtn.clicked.connect(self.start)
        self.start_pbtn.setToolTip("Start the calculation")
        btn_layout.addWidget(self.start_pbtn, alignment=Qt.AlignRight)

        # All three buttons have the same width
        btn_width = self.reset_pbtn.sizeHint().width()
        self.reset_pbtn.setFixedWidth(btn_width)
        self.stop_pbtn.setFixedWidth(btn_width)
        self.start_pbtn.setFixedWidth(btn_width)

        tab_layout.addLayout(btn_layout, row, 0, 1, tab_layout.columnCount())

        self.log.exit("main_tab")

    #
    # -----------------------------------------------
    #

    def new_cp_tab(self, tab_layout):
        self.log.entry("new_cp_tab(tab_layout)")

        spin   = [[None for _ in range(3)] for _ in range(4)]
        vector = [[0.00 for _ in range(3)] for _ in range(4)]

        self.new_cp   = {}
        self.bg_color = QColor("black")

        #
        # Build the user interface
        #

        name_lbl   = QLabel("<b>Name of color palette: </b>")
        name_edit  = QLineEdit(self)
        name_edit.setMaxLength(17)
        name_edit.setText("New Color Palette")
        layout = QHBoxLayout()
        layout.addWidget(name_lbl)
        layout.addWidget(name_edit)
        tab_layout.addLayout(layout)

        # Input for the 4 vectors

        lbl_str  = "<b>Cosine Palette-Method</b> based on Inigo Quilez"
        vector_title = QLabel(lbl_str)
        tab_layout.addWidget(vector_title)

        vectors = ["Brightness", "Contrast", "Frequency", "Phase"]

        row = 0
        for item in vectors:
            layout = QHBoxLayout()
            desc = QLabel(f"<b>{item}:</b>", self)
            layout.addWidget(desc, 1)
            column = 0
            for color in ["R: ", "G: ", "B: "]:
                spin[row][column] = QDoubleSpinBox()
                spin[row][column].setRange(0.0, 1.0)
                spin[row][column].setSingleStep(0.01)
                spin[row][column].setPrefix(color)
                layout.addWidget(spin[row][column], 0)
                column = column + 1
            tab_layout.addLayout(layout)
            row += 1
            self.log.write(f"spin={spin}")

        col_btn = QPushButton("Select background color", self)
        tab_layout.addWidget(col_btn)

        preview_label = QLabel()
        preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview_label.setMinimumSize(320, 320)
        preview_label.setStyleSheet("border: 1px dashed #999;")
        preview_label.setText("Preview window")
        tab_layout.addWidget(preview_label)

        button_line = QHBoxLayout()

        reset_btn = QPushButton("Reset")
        save_btn  = QPushButton("Save")
        button_line.addWidget(reset_btn)
        button_line.addWidget(save_btn)
        tab_layout.addLayout(button_line)

        # ----------------------------------------------------------------------

        def vector_to_cp():
            self.new_cp['name'] = f"{name_edit.text()} (♟️)"
            for row in range(4):
                for column in range(3):
                    vector[row][column] = spin[row][column].value()
            self.new_cp['brightnessR'] = vector[0][0]
            self.new_cp['brightnessG'] = vector[0][1]
            self.new_cp['brightnessB'] = vector[0][2]
            self.new_cp['contrastR']   = vector[1][0]
            self.new_cp['contrastG']   = vector[1][1]
            self.new_cp['contrastB']   = vector[1][2]
            self.new_cp['frequencyR']  = vector[2][0]
            self.new_cp['frequencyG']  = vector[2][1]
            self.new_cp['frequencyB']  = vector[2][2]
            self.new_cp['phaseR']      = vector[3][0]
            self.new_cp['phaseG']      = vector[3][1]
            self.new_cp['phaseB']      = vector[3][2]

        def preview_cp():

            vector_to_cp()
            R, G, B, A = self.bg_color.getRgb()
            self.new_cp['bg_R'] = R
            self.new_cp['bg_G'] = G
            self.new_cp['bg_B'] = B

            ff    = FractalFrame()
            image = QImage()

            frac_area = {
                'r_origin' : -1.9,
                'i_origin' : -1.2,
                'r_width'  : 2.43,
                'i_height' : 2.43
            }

            orig_image = ff.mandelbrot_frame(
                frac_area,
                100,
                250,
                250,
                self.new_cp
            )
            image = orig_image.scaledToWidth(
                310,
                Qt.TransformationMode.FastTransformation
            )
            pixmap = QPixmap.fromImage(image)
            preview_label.setPixmap(pixmap)

        def reset_cp():
            for i in range(4):
                for j in range(3):
                    spin[i][j].setValue(0.0)
            preview_label.setText("Preview window")

        def select_color():
            new_bg_color = QColorDialog.getColor(
                parent=self,
                title="Select color"
            )
            if new_bg_color.isValid():
                self.bg_color = new_bg_color
                preview_label.setStyleSheet("")
                preview_label.setText("")
                preview_cp()

        def save_cp():
            vector_to_cp()
            R, G, B , A = self.bg_color.getRgb()
            self.new_cp['bg_R'] = R
            self.new_cp['bg_G'] = G
            self.new_cp['bg_B'] = B
            self.cp_list.append(self.new_cp)
            self.log.write(f"self.cp_list=\n{pp.pformat(self.cp_list)}")
            self.save_color_palettes()
            self.cp_combo.addItem(self.new_cp['name'])
            self.cp_combo.setCurrentText(self.cp['name'])

        # ----------------------------------------------------------------------

        vectors = ["Brightness", "Contrast", "Frequency", "Phase"]
        row = 0
        for item in vectors:
            column = 0
            for color in ["R: ", "G: ", "B: "]:
                spin[row][column].valueChanged.connect(preview_cp)
                column = column + 1
            row = row + 1
        col_btn.clicked.connect(select_color)
        reset_btn.clicked.connect(reset_cp)
        save_btn.clicked.connect(save_cp)

        self.log.exit("new_cp_tab")

    #
    # -----------------------------------------------
    #

    def repeat_item(self, item):
        self.log.entry(f"repeat_item({item})")

        history_item = self.history_list[item]

        fa = history_item['frac_area']
        dd = history_item['draw_dim']
        il = history_item['iter_lim']
        cp = history_item['col_pal']
        fs = history_item['frac_set']
        jc = complex(
            history_item['real_julia_c'],
            history_item['imag_julia_c']
        )

        self.fw.set_parameters(fa, dd, il, cp, fs, jc)
        self.repetition = True
        self.fw.start_calculation()

        self.log.exit("repeat_item")

    #
    # -----------------------------------------------
    #

    def reset(self):
        self.log.entry("reset")

        self.rp_edit.setText(str(self.const_frac_area['r_origin']))
        self.ip_edit.setText(str(self.const_frac_area['i_origin']))
        self.width_edit.setText(str(self.const_frac_area['r_width']))
        self.height_edit.setText(str(self.const_frac_area['i_height']))

        self.x_dim_spin.setValue(self.const_draw_dim['width'])
        self.y_dim_spin.setValue(self.const_draw_dim['height'])
        self.dd_combo.setCurrentIndex(0)

        self.iter_lim_spin.setValue(self.const_iter_lim)

        self.cp = copy.copy(self.default_cp)
        self.cp_combo.setCurrentText(self.cp['name'])

        self.current_frac_set = self.default_frac_set
        self.julia_c = complex(10.0, 10.0)

        self.frac_area = copy.copy(self.const_frac_area)
        self.draw_dim = copy.copy(self.const_draw_dim)
        self.iter_lim = self.const_iter_lim
        self.repetition = True

        self.mandel_lbl.setStyleSheet(
            "font-weight: bold;"
            "outline: none; border: none;"
            "padding: 5px;"
            "background-color: green;"
            "color: white"
        )
        self.julia_lbl.setStyleSheet(
            "font-weight: bold;"
            "outline: none; border: none;"
            "padding: 5px;"
            "background-color: red;"
            "color: white"
        )

        self.start()

        self.log.write("reset")

    #
    # -----------------------------------------------
    #

    def save_color_palettes(self):
        self.log.entry("save_color_palettes()")

        try:
            with open(self.cps_file_name, 'w', encoding="utf-8") as f:
                json.dump(self.cp_list, f, ensure_ascii=False, indent=4)
        except BaseException as error:
            self.log.error(f"Error ({error}) with saving color palettes!")

        self.log.exit("save_color_palettes")

    #
    # -----------------------------------------------
    #

    def save_image(self):
        self.log.entry("save_image")

        image = self.fw.get_image()

        file_filters   = ["*.bmp", "*.jpg", "*.jpeg", "*.png"]
        initial_filter = file_filters[3]
        filters        = ";;".join(file_filters)

        self.log.write("file_filters=" + str(file_filters))
        self.log.write("initial_filter=" + initial_filter)
        self.log.write("filters=" + filters)

        file_name, selected_filter = QFileDialog.getSaveFileName(
            self,
            "Save fractal image as...",
            "./qtFractals_image.png",
            filters,
            initial_filter
        )
        self.log.write(f"file_name={file_name}")
        self.log.write(f"selected_filter={selected_filter}")
        if file_name == "":
            self.log.write("save_image")
            return

        result = image.save(file_name, None, 100)
        if result:
            self.log.write("Image successful saved.")
        else:
            self.log.error("Image not saved!")

        self.log.write("save_image")

    #
    # -----------------------------------------------
    #

    def set_default_values(self):
        self.log.entry("set_default_values()")

        self.fractal_calculation = False
        self.video_creation      = False
        self.video_statistics    = False

        self.max_cpus = mp.cpu_count() - 1

        # Default coordinates of the fractal (HD ratio)
        self.frac_area = {
            'r_origin' : -2.6,
            'i_origin' : -1.2,
            'r_width'  : 4.33,
            'i_height' : 2.43
        }
        self.const_frac_area = copy.copy(self.frac_area)

        # c for Julia set
        self.julia_c = complex(10.0, 10.0)

        # Default dimensions of the fractal window (HD:)
        self.draw_dim = {'width': 1280, 'height': 720}
        self.const_draw_dim = copy.copy(self.draw_dim)

        self.c_ratio = 0.0
        self.d_ratio = 0.0

        # Default iteration limit
        self.iter_lim = 100
        self.const_iter_lim = self.iter_lim

        # Default drawing dimensions to select

        self.user_x_dim = "1280"
        self.user_y_dim = "720"
        gcd_value = math.gcd(1280, 720)
        self.user_ratio = f"[{1280/gcd_value}:{729/gcd_value}]"

        self.sel_draw_dim = {
            'HD'              : "1280 x  720 [1.78:1] (HD)",
            'Full HD'         : "1920 x 1080 [1.78:1] (Full HD)",
            'Full QHD'        : "2560 × 1440 [1.78:1] (Full QHD)",
            'Ultra-Wide WQHD' : "3440 x 1440 [2.33:1] (UWQHD / CinemaScope)",
            '4K Ultra HD'     : "3840 × 2160 [1.78:1] (4K Ultra HD)",
            '8K Ultra HD'     : "7680 × 4320 [1.78:1] (8K Ultra HD)",
            'User'            : f"{self.user_x_dim} x {self.user_y_dim} [1.78:1]"
        }

        # Default fractal set to calculate
        self.default_frac_set = "Mandelbrot"
        self.current_frac_set = self.default_frac_set

        # Default color palette

        app_data_dir = user_data_path(APP_NAME, "OdysseusLSe")
        self.cps_file_name = app_data_dir.joinpath("color_palettes.json")

        cp = self.load_color_palettes()
        if cp is not None:
            self.cp = copy.copy(cp)
        else:
            # Load the builtin basic color palettes.
            self.cp = copy.copy(self.load_builtin_cps())
        self.default_cp = copy.copy(self.cp)
        self.log.write(f"self.cp=\n{pp.pformat(self.cp)}")

        # Flag initial calculation as a repetition
        self.repetition = True

        self.log.exit("set_default_values")

    #
    # -----------------------------------------------
    #

    def showEvent(self, event):
        super().showEvent(event)

        chain = [
            self.btn_back, self.btn_forward, self.rp_edit, self.ip_edit,
            self.width_edit, self.height_edit, self.x_dim_spin, self.y_dim_spin,
            self.dd_combo, self.iter_lim_spin, self.cp_combo, self.reset_pbtn,
            self.stop_pbtn, self.start_pbtn
        ]
        for a, b in zip(chain, chain[1:]):
            QWidget.setTabOrder(a, b)

    #
    # -----------------------------------------------
    #

    def show_history(self):
        self.log.entry("show_history")

        self.fh.show_history_list(self.history_list, self.fw)

        if self.fh.repeat():
            item = self.fh.item_of_history()
            self.log.write(f"item={item}")
            self.repeat_item(item)
            self.history_index = item
        elif self.fh.history_clear():
            self.history_list.clear()
            self.history_index = -1
        else:
            self.history_index = len(self.history_list) - 1

        self.log.write("show_history")

    #
    # -----------------------------------------------
    #

    def show_readme(self):
        self.log.entry("show_readme()")

        readme_file = QFile(":/README.html")
        dialog = ReadmeDialog(readme_file, self)
        dialog.exec()

        self.log.exit("show_readme")

    #
    # -----------------------------------------------
    #

    def start(self):
        self.log.entry("start()")

        try:
            ro = float(self.rp_edit.text().strip())
            io = float(self.ip_edit.text().strip())
            rw = float(self.width_edit.text().strip())
            ih = float(self.height_edit.text().strip())

            xd = self.x_dim_spin.value()
            yd = self.y_dim_spin.value()

            if rw <= 0 or ih <= 0:
                self.status_lbl.setText("Negative or zero dimensions!")
                self.log.warning("Negative or zero dimensions!")
                self.log.exit("start")
                return

        except ValueError:
            self.status_lbl.setText("Invalid input!")
            self.log.warning("Invalid input!")
            self.log.exit("start")
            return

        self.frac_area = {
            'r_origin': ro,
            'i_origin': io,
            'r_width' : rw,
            'i_height': ih
        }
        self.log.write(f"self.frac_area={self.frac_area}")

        self.draw_dim = {
            'width' : xd,
            'height': yd
        }
        self.log.write(f"self.draw_dim={self.draw_dim}")

        text = self.cp_combo.currentText()
        for element in self.cp_list:
            if text == element['name']:
                self.cp = copy.copy(element)

        self.trigger_calculation()
        self.log.exit("start")

    #
    # -----------------------------------------------
    #

    def stop(self):
        self.log.entry("stop()")

        if self.fractal_calculation:
            self.fw.stop()

        if self.video_creation:
            self.fv.stop()
            self.video_creation = False

        self.log.exit("stop")

    #
    # -----------------------------------------------
    #

    def theme_changed_by_os(self, scheme):
        self.log.entry("theme_changed_by_os(scheme)")

        self.toggle_theme(True)

        self.log.exit("theme_changed_by_os")

    #
    # -----------------------------------------------
    #

    def toggle_fractal_window(self):
        self.log.entry("toggle_fractal_window()")

        if not hasattr(self, 'fw'):
            self.is_fw_visible = False
            self.status_lbl.setText("Error: Fractal window not available!")
            self.log.error("Error: Fractal window not available!")
            self.log.exit("toggle_fractal_window")
            return

        if self.is_fw_visible:
            self.fw.hide()
        else:
            self.fw.show()

        self.is_fw_visible = not self.is_fw_visible

        self.log.exit("toggle_fractal_window")

    #
    # -----------------------------------------------
    #

    def toggle_theme(self, use_sytem_theme=False):
        self.log.entry(f"toggle_theme({use_sytem_theme})")

        if not use_sytem_theme:
            self.theme_userdefined = True

        if self.theme_userdefined and use_sytem_theme:
            self.log.exit("toggle_theme")
            return

        if use_sytem_theme:
            self.current_theme = app.styleHints().colorScheme()
        else:
            if self.current_theme == Qt.ColorScheme.Light:
                self.current_theme = Qt.ColorScheme.Dark
            else:
                self.current_theme = Qt.ColorScheme.Light

        if self.current_theme == Qt.ColorScheme.Light:

            # Load stylesheet from a file
            style_file = QFile(":/ui/light_style.css")
            if style_file.open(QFile.ReadOnly | QFile.Text):
                stream = QTextStream(style_file)
                app.setStyleSheet(stream.readAll())
            else:
                self.log.warning(
                    'WARNING: Stylesheet ":/ui/light_style.css" not found!'
                )

        else:

            # Load stylesheet from a file
            style_file = QFile(":/ui/dark_style.css")
            if style_file.open(QFile.ReadOnly | QFile.Text):
                stream = QTextStream(style_file)
                app.setStyleSheet(stream.readAll())
            else:
                self.log.warning(
                    'WARNING: Stylesheet ":/ui/dark_style.css" not found!'
                )

        self.log.exit("toggle_theme")

    #
    # -----------------------------------------------
    #

    def trigger_calculation(self):
        self.log.entry("trigger_calculation()")

        self.fractal_calculation = True
        self.enable_widgets(False)
        self.progress_bar.setValue(0)

        self.iter_lim = self.iter_lim_spin.value()
        self.log.write("self.iter_lim=" + str(self.iter_lim))

        self.fw.set_parameters(
            self.frac_area,
            self.draw_dim,
            self.iter_lim,
            self.cp,
            self.current_frac_set,
            self.julia_c
        )

        self.fw.start_calculation()

        self.log.exit("trigger_calculation")

    #
    # -----------------------------------------------
    #

    def update_progress(self, value):
        self.log.entry(f"update_progress(value={value})")

        if value == 1:

            self.log.write(f"Calculation started (value={value})")

            self.enable_widgets(False)

            frac_area, draw_dim, iter_lim, frac_set, julia_c = self.fw.get_parameters()

            self.frac_area        = copy.copy(frac_area)
            self.draw_dim         = copy.copy(draw_dim)
            self.iter_lim         = iter_lim
            self.current_frac_set = frac_set
            self.julia_c          = julia_c
            self.log.write(f"self.current_frac_set={self.current_frac_set}")

            # Adapt text fields to current values

            self.rp_edit.setText(str(self.frac_area['r_origin']))
            self.ip_edit.setText(str(self.frac_area['i_origin']))
            self.width_edit.setText(str(self.frac_area['r_width']))
            self.height_edit.setText(str(self.frac_area['i_height']))

            self.x_dim_spin.setValue(self.draw_dim['width'])
            self.y_dim_spin.setValue(self.draw_dim['height'])

            # Adapt range of progress bar to current y-dimension of drawing
            self.progress_bar.setRange(0, self.draw_dim['height'])

            self.iter_lim_spin.setValue(self.iter_lim)

            if self.current_frac_set == "Mandelbrot":
                self.mandel_lbl.setStyleSheet(
                    "font-weight: bold;"
                    "outline: none; border: none;"
                    "padding: 5px;"
                    "background-color: green;"
                    "color: white"
                )
                self.julia_lbl.setStyleSheet(
                    "font-weight: bold;"
                    "outline: none; border: none;"
                    "padding: 5px;"
                    "background-color: red;"
                    "color: white"
                )
            else:
                self.mandel_lbl.setStyleSheet(
                    "font-weight: bold;"
                    "outline: none; border: none;"
                    "padding: 5px;"
                    "background-color: red;"
                    "color: white"
                )
                self.julia_lbl.setStyleSheet(
                    "font-weight: bold;"
                    "outline: none; border: none;"
                    "padding: 5px;"
                    "background-color: green;"
                    "color: white"
                )

            self.mandel_lbl.update()
            self.julia_lbl.update()

        self.log.write(f"value={value}/{self.draw_dim['height']}")

        percent = int((value / self.progress_bar.maximum()) * 100)
        self.status_lbl.setText(f"Progress: {percent}%")

        self.progress_bar.setValue(value)

        self.log.exit("update_progress")

    #
    # -----------------------------------------------
    #

    def video_tab(self, tab_layout):
        self.log.entry("video_tab(tab_layout)")

        title         = []
        rp_edit       = []
        ip_edit       = []
        width_edit    = []
        height_edit   = []
        iter_lim_spin = []
        grab_btn      = []

        # ----------------------------------------------------------------------

        def create_line():
            line = QFrame()
            line.setFrameShape(QFrame.Shape.HLine)
            line.setStyleSheet("QFrame {height: 1px;}")
            return line

        def grab(item):
            frac_area, dd, iter_lim, fd, jc = self.fw.get_parameters()
            rp_edit[item].setText(str(frac_area['r_origin']))
            ip_edit[item].setText(str(frac_area['i_origin']))
            width_edit[item].setText(str(frac_area['r_width']))
            height_edit[item].setText(str(frac_area['i_height']))
            iter_lim_spin[item].setValue(iter_lim)

            dd_width.setText(str(dd['width']))
            dd_height.setText(str(dd['height']))

        def input_area():

            title.append(QLabel("<b>First Mandelbrot set</b>", self))
            title.append(QLabel("<b>Last Mandelbrot set</b>", self))

            for loop in range(0, 2, 1):
                self.log.write(f"loop={loop}")

                title[loop].setAlignment(Qt.AlignmentFlag.AlignCenter)
                tab_layout.addWidget(title[loop])

                param_layout = QFormLayout()

                bottom = self.frac_area['r_origin']
                top    = self.frac_area['r_origin'] + self.frac_area['r_width']
                rp_edit.append(QLineEdit(self))
                rp_edit[loop].setText(str(self.const_frac_area['r_origin']))
                rp_edit[loop].setValidator(QDoubleValidator(bottom, top, 15))
                param_layout.addRow(
                    "<b>Origin of real part</b>:",
                    rp_edit[loop]
                )

                bottom = self.frac_area['i_origin']
                top    = self.frac_area['i_origin'] + self.frac_area['i_height']
                ip_edit.append(QLineEdit(self))
                ip_edit[loop].setText(str(self.const_frac_area['i_origin']))
                ip_edit[loop].setValidator(QDoubleValidator(bottom, top, 15))
                param_layout.addRow(
                    "<b>Origin of imag. part</b>:",
                    ip_edit[loop]
                )

                bottom = 0.00000000001
                top    = self.frac_area['r_width']
                width_edit.append(QLineEdit(self))
                width_edit[loop].setText(str(self.const_frac_area['r_width']))
                width_edit[loop].setValidator(QDoubleValidator(bottom, top, 15))
                param_layout.addRow(
                    "<b>Width</b>:",
                    width_edit[loop]
                )

                bottom = 0.00000000001
                top    = self.frac_area['i_height']
                height_edit.append(QLineEdit(self))
                height_edit[loop].setText(str(self.const_frac_area['i_height']))
                height_edit[loop].setValidator(QDoubleValidator(bottom, top, 15))
                param_layout.addRow(
                    "<b>Height</b>:",
                    height_edit[loop]
                )

                iter_lim_spin.append(QSpinBox())
                iter_lim_spin[loop].setRange(100, 10000)
                iter_lim_spin[loop].setValue(self.const_iter_lim)
                param_layout.addRow(
                    "<b>Iteration limit</b>:",
                    iter_lim_spin[loop]
                )

                tab_layout.addLayout(param_layout)

                # "Grab" Button
                grab_btn.append(QPushButton('Grab current Mandelbrot set', self))
                grab_btn[loop].clicked.connect(lambda checked=False, item=loop: grab(item))
                tab_layout.addWidget(grab_btn[loop])

                # Separation line
                tab_layout.addWidget(create_line())

        def cp_changed(text):
            for element in self.cp_list:
                if text == element['name']:
                    self.cp = copy.copy(element)

        # ----------------------------------------------------------------------

        input_area()

        row = QHBoxLayout()
        label  = QLabel("<b>Resolution</b>:", self)
        row.addWidget(label)

        label  = QLabel("Width:", self)
        row.addWidget(label)

        dd_width = QLineEdit(self)
        dd_width.setText("1280")
        dd_width.setValidator(QIntValidator(100, 10000))
        dd_width.setFixedWidth(50)
        row.addWidget(dd_width)

        label  = QLabel("x   Height:", self)
        row.addWidget(label)

        dd_height = QLineEdit(self)
        dd_height.setText("720")
        dd_height.setValidator(QIntValidator(100, 10000))
        dd_height.setFixedWidth(50)
        row.addWidget(dd_height)

        tab_layout.addLayout(row)

        row = QHBoxLayout()
        label  = QLabel("<b>Choose color palette:</b>")
        row.addWidget(label)
        cp_combo = QComboBox()
        for element in self.cp_list:
            cp_combo.addItem(element['name'])
            if element['name'] == self.cp['name']:
                cp_combo.setCurrentText(element['name'])
        cp_combo.currentTextChanged.connect(cp_changed)
        row.addWidget(cp_combo)
        cp_combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        cp_combo.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        cp_combo.setItemDelegate(QStyledItemDelegate(cp_combo))

        tab_layout.addLayout(row)

        row = QHBoxLayout()

        label  = QLabel("<b>FPS</b>:", self)
        fps_spin = QSpinBox()
        fps_spin.setRange(5, 120)
        fps_spin.setValue(10)
        row.addWidget(label)
        row.addWidget(fps_spin)

        label  = QLabel("<b>Seconds</b>:", self)
        sec_spin = QSpinBox()
        sec_spin.setRange(1, 9999)
        sec_spin.setValue(1)
        row.addWidget(label)
        row.addWidget(sec_spin)

        label  = QLabel("<b>CPUs</b>:", self)
        cpu_spin = QSpinBox()
        cpu_spin.setRange(1, self.max_cpus)
        cpu_spin.setValue(1)
        row.addWidget(label)
        row.addWidget(cpu_spin)

        tab_layout.addLayout(row)

        tab_layout.addWidget(create_line())

        check_layout = QHBoxLayout()

        statistics = QCheckBox("Show statistics")
        statistics.setChecked(False)
        self.video_statistics = False
        check_layout.addWidget(statistics)

        iter_lg = QCheckBox("Adapt iteration by log")
        iter_lg.setChecked(False)
        self.iter_lim_lg = False
        check_layout.addWidget(iter_lg)

        tab_layout.addLayout(check_layout)

        tab_layout.addWidget(create_line())

        btn_layout = QHBoxLayout()

        # "Reset" button
        self.reset_vbtn = QPushButton(QIcon(":/ui/reset.png"), "Reset")
        self.reset_vbtn.setToolTip("Reset to default values")
        btn_layout.addWidget(self.reset_vbtn, alignment=Qt.AlignLeft)

        # "Stop" button
        self.stop_vbtn = QPushButton(QIcon(":/ui/stop.png"), "Stop")
        self.stop_vbtn.setToolTip("Stop video creation")
        btn_layout.addWidget(self.stop_vbtn, alignment=Qt.AlignCenter)

        # "Start" button
        self.start_vbtn = QPushButton(QIcon(":/ui/start.png"), "Start")
        self.start_vbtn.setToolTip("Start video creation")
        btn_layout.addWidget(self.start_vbtn, alignment=Qt.AlignRight)

        # All three buttons have the same width
        btn_width = self.reset_vbtn.sizeHint().width()
        self.reset_vbtn.setFixedWidth(btn_width)
        self.stop_vbtn.setFixedWidth(btn_width)
        self.start_vbtn.setFixedWidth(btn_width)
        tab_layout.addLayout(btn_layout)

        # ----------------------------------------------------------------------

        def reset_clicked():
            self.log.entry("reset_clicked()")

            for loop in range(0, 2, 1):
                rp_edit[loop].setText(str(self.const_frac_area['r_origin']))
                ip_edit[loop].setText(str(self.const_frac_area['i_origin']))
                width_edit[loop].setText(str(self.const_frac_area['r_width']))
                height_edit[loop].setText(str(self.const_frac_area['i_height']))
                iter_lim_spin[loop].setValue(self.const_iter_lim)

            cp_combo.setCurrentText(self.cp['name'])

            dd_width.setText("1280")
            dd_height.setText("720")
            fps_spin.setValue(10)
            sec_spin.setValue(1)
            cpu_spin.setValue(1)
            statistics.setChecked(False)
            iter_lg.setChecked(False)

            self.log.exit("reset_clicked")

        def start_clicked():
            self.log.entry("start_clicked()")

            # From string to float/int

            real_part = []
            real_part.append(float(rp_edit[0].text()))
            real_part.append(float(rp_edit[1].text()))

            imag_part = []
            imag_part.append(float(ip_edit[0].text()))
            imag_part.append(float(ip_edit[1].text()))

            width = []
            width.append(float(width_edit[0].text()))
            width.append(float(width_edit[1].text()))

            height = []
            height.append(float(height_edit[0].text()))
            height.append(float(height_edit[1].text()))

            iter_lim = []
            iter_lim.append(iter_lim_spin[0].value())
            iter_lim.append(iter_lim_spin[1].value())

            if statistics.isChecked():
                self.video_statistics = True
                self.log.write("self.video_statistics=True")
            else:
                self.video_statistics = False
                self.log.write("self.video_statistics=False")

            if iter_lg.isChecked():
                self.iter_lim_lg = True
                self.log.write("self.video_statistics=True")
            else:
                self.iter_lim_lg = False
                self.log.write("self.video_statistics=False")

            text = cp_combo.currentText()
            for element in self.cp_list:
                if text == element['name']:
                    self.cp = copy.copy(element)

            self.video_parameters = {
                'rp'  : real_part,
                'ip'  : imag_part,
                'w'   : width,
                'h'   : height,
                'il'  : iter_lim,
                'ddw' : int(dd_width.text()),
                'ddh' : int(dd_height.text()),
                'cp'  : self.cp,
                'fps' : fps_spin.value(),
                'sec' : sec_spin.value(),
                'cpu' : cpu_spin.value(),
                'time': 0.0
            }

            self.fv = FractalVideo(
                self,
                APP_NAME,
                self.video_statistics,
                self.iter_lim_lg
            )
            self.fv.create_video(self.video_parameters)
            self.video_creation = True

            self.log.exit("start_clicked")

        # ----------------------------------------------------------------------

        self.reset_vbtn.clicked.connect(reset_clicked)
        self.stop_vbtn.clicked.connect(self.stop)
        self.start_vbtn.clicked.connect(start_clicked)

        self.log.exit("video_tab")


#
# -----------------------------------------------
# The application runs until the window will be closed
# -----------------------------------------------
#

if __name__ == "__main__":

    mp.freeze_support()

    welcome_string = f"Welcome to '{APP_NAME}-{APP_VERSION}'"
    parser = argparse.ArgumentParser(description=welcome_string)
    parser.add_argument(
        "-d", "--debug", type=int, default=0,
        help="Write debug information"
    )
    args = parser.parse_args()

    if args.debug == 0:

        print("No debug information!")
        pylog.basicConfig(level=pylog.ERROR)

    else:

        log_dir = user_log_path(APP_NAME, "OdysseusLSe")
        print(f"Directory for log: {log_dir}")

        try:
            log_dir.mkdir(exist_ok=True, parents=True)
        except BaseException as error:
            print(f"Directory for log: ({error})!")

        log_file = f"{APP_NAME}-{APP_VERSION}.log"
        log_full_path = log_dir.joinpath(log_file)

        print(f"Debug information is written in '{log_file}'")
        pylog.basicConfig(
            filename=log_full_path,
            filemode="w",
            level=pylog.DEBUG,
            style="{",
            format="{asctime} [{levelname:5}] {message}"
        )

    app = QtWidgets.QApplication([])
    app.setStyle('Fusion')
    app.setApplicationName(APP_NAME)

    if splash:
        splash.update_text("Starting application ...")

    # -----------------------------------------------
    # Set application font depending on OS
    # -----------------------------------------------

    font = QFontDatabase.systemFont(QFontDatabase.SystemFont.GeneralFont)
    if OS_NAME.lower() == "darwin":
        font.setPointSize(13)
        path_2_icon = APP_M_ICON
    elif OS_NAME.lower() == "windows":
        families = set(QFontDatabase.families())
        if "Segoe UI Variable Text" in families:
            font.setFamilies(["Segoe UI Variable Text", "Segoe UI"])
        else:
            font.setFamilies(["Segoe UI"])
        font.setPointSize(10)
        path_2_icon = APP_W_ICON
    else:
        # OS_NAME.lower() == "linux"
        font.setPointSize(10)
        path_2_icon = APP_L_ICON

    app.setFont(font)

    # -----------------------------------------------
    # Set application icon
    # -----------------------------------------------

    try:
        app.setWindowIcon(QIcon(path_2_icon))
    except Exception:
        print("Cannot load application icon!")

    window = MainWindow(path_2_icon)
    window.show()

    app.processEvents()

    if splash and splash.is_alive():
        splash.close()

    window.raise_()
    window.activateWindow()

    sys.exit(app.exec())
