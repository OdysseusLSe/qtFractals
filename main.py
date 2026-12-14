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

# from pickle import TRUE

import argparse
import cv2
import copy
import json
import math
import platform
import re
import sys
import time

import logging as pylog
import matplotlib.pyplot as plt
import multiprocessing as mp
import pprint as pp


from matplotlib.patches import Rectangle
from pathlib import Path
from platformdirs import user_cache_path, user_log_path

from PySide6.QtCore import (
    QFile,
    QIODevice,
    QJsonDocument,
    QLocale,
    Qt,
    QThread,
    QTextStream,
    QUrl
)
from PySide6.QtGui import (
    QAction,
    QColor,
    QDoubleValidator,
    QIcon,
    QImage,
    QIntValidator,
    QKeySequence,
    QPixmap
)
from PySide6 import QtWidgets
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QColorDialog,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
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
    QTabWidget,
    QVBoxLayout,
    QWidget
)

from PySide6.QtWebEngineWidgets import QWebEngineView

from FractalFrame import FractalFrame
from FractalHistory import FractalHistory
from FractalWindow import FractalWindow
from FrameCreator import FrameCreator
from Logging import Logging

import resources_rc

APP_NAME    = "qtFractals"
APP_VERSION = "v2.261214.3"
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

        self.setWindowTitle(f"{APP_NAME} {APP_VERSION}")

        self.log.write(f"--- {APP_NAME} {APP_VERSION} ---")
        self.log.entry(f"__init__('{path_2_icon}')")

        try:
            self.setWindowIcon(QIcon(path_2_icon))
        except Exception:
            self.status_lbl.setText("Cannot load window icon!")
            self.log.warning("Cannot load window icon!")

        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

        # Load the stylesheet from a file
        style_file = QFile(":/ui/style.css")
        if style_file.open(QFile.ReadOnly | QFile.Text):
            stream = QTextStream(style_file)
            self.setStyleSheet(stream.readAll())
        else:
            self.log.error('Stylesheet ":/ui/style.css" not found!')

        # Flags for ending apppliication and if fractal window is visible
        self.end_application = False
        self.is_fw_visible   = False

        # Initiate status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_lbl = QLabel("Ready")
        self.status_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_bar.addWidget(self.status_lbl, 1)

        # Build the menu bar with all the menus and actions
        self.build_menu_bar()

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
            self.history_index = None
        else:
            self.history_index = len(self.history_list) - 1
        self.log.write(f"self.history_list=\n{pp.pformat(self.history_list)}")

        # Extract user defined color palettes from history list.
        user_cp_list = []
        for item in self.history_list:
            cp_name = item['col_pal']['name']
            if "(*)" in cp_name:
                self.log.write(f"user defined cp={cp_name}")
                if cp_name not in user_cp_list:
                    self.cp_list.append(item['col_pal'])
                    user_cp_list.append(cp_name)
                    log_string = pp.pformat(self.cp_list)
                    self.log.write(f"self.cp_list=\n{log_string}")
                    self.cp_combo.addItem(cp_name)

        self.log.exit("__init__")

    #
    # -----------------------------------------------
    #

    def build_main_window(self):
        self.log.entry("build_main_window()")

        main_container = QWidget()
        main_layout    = QVBoxLayout()

        tabs = QTabWidget()
        tabs.setTabPosition(QTabWidget.TabPosition.West)
        tabs.setMovable(True)

        # Title of the main window
        self.setWindowTitle(APP_NAME + " " + APP_VERSION)

        parameter_layout = QGridLayout()
        self.parameter_tab(parameter_layout)
        parameter_container = QWidget()
        parameter_container.setLayout(parameter_layout)
        tabs.addTab(parameter_container, "Parameters")

        video_layout = QVBoxLayout()
        self.video_tab(video_layout)
        video_container = QWidget()
        video_container.setLayout(video_layout)
        tabs.addTab(video_container, "Video")

        new_cp_layout = QVBoxLayout()
        self.new_cp_tab(new_cp_layout)
        new_cp_container = QWidget()
        new_cp_container.setLayout(new_cp_layout)
        tabs.addTab(new_cp_container, "New Color palette")

        main_layout.addWidget(tabs)

        # Progress bar
        self.progress_bar = QtWidgets.QProgressBar(self)
        self.progress_bar.setRange(0, self.const_draw_dim['height'])
        self.progress_bar.setValue(0)
        main_layout.addWidget(self.progress_bar)

        main_container.setLayout(main_layout)

        self.setCentralWidget(main_container)

        self.log.exit("build_main_window")

    #
    # -----------------------------------------------
    #

    def build_menu_bar(self):
        self.log.entry("build_menu_bar()")

        self.status_lbl.setText("Ready")

        # Create the menu bar
        menu_bar = self.menuBar()

        # Create the "File" menu
        file_menu = QMenu("&File", self)
        menu_bar.addMenu(file_menu)

        # Create the "Save" action
        self.save_action = QAction("&Save", self)
        self.save_action.setShortcut(QKeySequence("Ctrl+S"))
        self.save_action.setStatusTip("Save image")
        self.save_action.triggered.connect(self.save_image)
        file_menu.addAction(self.save_action)

        # Create the "Quit" action
        self.quit_action = QAction("&Quit", self)
        self.quit_action.setShortcut(QKeySequence("Ctrl+Q"))
        self.quit_action.setStatusTip("Quit qtFractals")
        self.quit_action.triggered.connect(self.end_app)
        file_menu.addAction(self.quit_action)

        # Create the "Misc" menu
        misc_menu = QMenu("&Misc", self)
        menu_bar.addMenu(misc_menu)

        # Create the "Show history" action
        self.shis_action = QAction("Show &history", self)
        self.shis_action.setShortcut(QKeySequence("Ctrl+Shift+H"))
        self.shis_action.setStatusTip("Show history")
        self.shis_action.triggered.connect(self.show_history)
        misc_menu.addAction(self.shis_action)

        """
        # Create the "New color palette" action
        self.ncop_action = QAction("&New color palette", self)
        self.ncop_action.setShortcut(QKeySequence("Ctrl+Shift+N"))
        self.ncop_action.setStatusTip("New color palette")
        self.ncop_action.triggered.connect(self.new_color_palette)
        misc_menu.addAction(self.ncop_action)

        # Create the "Zoom video" action
        self.zoom_action = QAction("Zoom &video", self)
        self.zoom_action.setShortcut(QKeySequence("Ctrl+Shift+V"))
        self.zoom_action.setStatusTip("Create zoom video")
        self.zoom_action.triggered.connect(self.zoom_video)
        misc_menu.addAction(self.zoom_action)

        misc_menu.addSeparator()
        """

        # Create the "Toggle theme" action
        self.tt_action = QAction("Toggle &theme", self)
        self.tt_action.setShortcut(QKeySequence("Ctrl+Shift+T"))
        self.tt_action.setStatusTip("Toggle theme")
        self.tt_action.triggered.connect(self.toggle_theme)
        misc_menu.addAction(self.tt_action)

        # Create the "Help" menu
        help_menu = QMenu("&Help", self)
        menu_bar.addMenu(help_menu)

        # Create the "Read me" action
        self.read_action = QAction("Show &Readme", self)
        self.read_action.setShortcut(QKeySequence("Ctrl+R"))
        self.read_action.setStatusTip("Show Readme")
        self.read_action.triggered.connect(self.show_readme)
        help_menu.addAction(self.read_action)

        # MAC FIX: Connect the menu's hovered signal to a custom slots pipeline
        file_menu.hovered.connect(self.update_mac_status_bar)
        misc_menu.hovered.connect(self.update_mac_status_bar)
        help_menu.hovered.connect(self.update_mac_status_bar)

        self.log.exit("build_menu_bar")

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
            self.history_index = len(self.history_list) - 1
            self.fh.save_history(self.history_list, thumbnail, thumbnail_name)

            if len(self.history_list) == 0:
                self.history_index = None
            else:
                self.history_index = len(self.history_list) - 1

        else:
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

        if self.is_new_cp:
            self.is_new_cp = False
            self.log.write("New color palette --> no redraw.")
        else:
            self.log.write("No new color palette --> redraw.")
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

    def create_video(self):
        self.log.entry("create_video")

        real_part     = self.video_parameters['rp']
        imag_part     = self.video_parameters['ip']
        width         = self.video_parameters['w']
        height        = self.video_parameters['h']
        iter_lim      = self.video_parameters['il']
        dd_width      = self.video_parameters['ddw']
        dd_height     = self.video_parameters['ddh']
        color_palette = self.video_parameters['cp']
        fps           = self.video_parameters['sec']
        sec           = self.video_parameters['fps']
        cpu           = self.video_parameters['cpu']

        cp = copy.copy(color_palette)

        self.video_frame_list = []

        # Center of the start area and end area
        cr_start = real_part[0] + width[0]  / 2
        cr_end   = real_part[1] + width[1]  / 2
        ci_start = imag_part[0] + height[0] / 2
        ci_end   = imag_part[1] + height[1] / 2

        # Calculate steps between pics
        zoom_in = width[0] > width[1]
        num_of_frames = fps * sec
        ease_data = []
        power = 4
        for step in range(num_of_frames):
            t = step / (num_of_frames - 1)
            ease_data.append(1 - ((1 - t) ** power) if zoom_in else t ** power)

        # Create cache directory for video
        dir_time = time.time()
        dir_path = self.cache_dir.joinpath(f"{APP_NAME}.video-{dir_time}")
        try:
            dir_path.mkdir(exist_ok=True, parents=True)
        except BaseException as error:
            self.log.error(f"Directory for video frames ({error})!")
            self.log.exit("create_video")
            return

        # Base for video rendering is built

        self.video_id['name']  = Path(f"{APP_NAME}-{dir_time}.mp4")
        self.video_id['cache'] = dir_path

        self.enable_widgets(False)
        self.video_creation      = True
        self.stop_video_creation = False

        # Preparations for the forthcoming for-loop
        self.progress_bar.setRange(0, num_of_frames)
        self.progress_bar.setValue(0)
        self.status_lbl.setText(self.lifesign[0])

        #
        # Start calculation of frames and rendering of video
        #

        parameters = []
        for step in range(num_of_frames):

            factor = ease_data[step]

            current_width  = width[0]  + (width[1]  - width[0])  * factor
            current_height = height[0] + (height[1] - height[0]) * factor

            current_cr = cr_start + (cr_end - cr_start) * factor
            current_ci = ci_start + (ci_end - ci_start) * factor

            current_il = iter_lim[0] + int((iter_lim[1] - iter_lim[0]) * factor)

            frac_area = {
                'realOrigin': current_cr - current_width  / 2,
                'imagOrigin': current_ci - current_height / 2,
                'realWidth' : current_width,
                'imagHeight': current_height
            }
            parameters.append((
                step, frac_area, current_il, dd_width, dd_height, cp, dir_path
            ))

        # Create thread and worker
        self.thread = QThread()
        self.worker = FrameCreator(parameters, cpu)
        self.worker.moveToThread(self.thread)

        #
        # Connect signals and slots
        #

        self.thread.started.connect(self.worker.create_frames)

        self.worker.threadlog.connect(self.threadlog)
        self.worker.progress.connect(self.show_rendering_progress)
        self.worker.finished.connect(self.frames_to_video)
        self.worker.newframe.connect(self.frame_preview)
        # self.thread.finished.connect(self.thread.deleteLater)
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)

        self.video_parameters['time'] = time.time()
        self.thread.start()

        log_string = f"self.thread.isRunning()={self.thread.isRunning()}"
        self.log.write(log_string)

        self.log.exit("create_video")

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

        self.toggle_btn.setEnabled(flag)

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
    #

    def frame_preview(self, frame_name, mp_pid, iter_limit, calc_time):
        log_str = f"'{frame_name}',{mp_pid},{iter_limit},{calc_time}"
        self.log.entry(f"frame_preview({log_str})")

        video_frame_item = {
            'frame_name' : frame_name,
            'frame'      : QImage(),
            'mp_pid'     : mp_pid,
            'iter_limit' : iter_limit,
            'calc_time'  : calc_time
        }

        self.video_frame_list.append(video_frame_item)

        dir_path        = self.video_id['cache']
        frame_full_path = dir_path.joinpath(frame_name)

        image = QImage()
        success = image.load(str(frame_full_path))

        if success:
            self.fw.realtime_update(image, frame_name)
        else:
            self.log.error(f"Unable to load '{frame_name}' for preview!")

        self.log.exit("frame_preview")

    #
    # -----------------------------------------------
    #

    def frames_to_video(self):
        self.log.entry("frames_to_video()")

        dd_width   = self.video_parameters['ddw']
        dd_height  = self.video_parameters['ddh']
        fps        = self.video_parameters['fps']
        dir_path   = self.video_id['cache']
        video_name = self.video_id['name']

        video_full_path = dir_path.joinpath(video_name)
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        video = cv2.VideoWriter(
            str(video_full_path), fourcc, fps, (dd_width, dd_height)
        )

        frame_list = list(dir_path.glob("*.jpg"))
        frame_list.sort()
        self.log.write(f"frame_list=\n{pp.pformat(frame_list)}")

        for step in range(len(frame_list)):
            frame_name = frame_list[step]
            frame = cv2.imread(str(frame_name))
            video.write(frame)
            self.log.write(f"'{frame_name}' added to video.")

        video.release()
        video_time = time.time() - self.video_parameters['time']
        self.video_parameters['time'] = video_time
        self.log.write(f"Video '{video_name}' created in '{dir_path}'.")

        logger    = pylog.getLogger(__name__)
        log_value = logger.getEffectiveLevel()
        log_name  = pylog.getLevelName(log_value)
        self.log.write(f"log_value,log_name={log_value},'{log_name}'")

        fps = self.video_parameters['fps']
        sec = self.video_parameters['sec']
        lbl_text = f"{fps * sec} frames rendered in {video_time} seconds."
        self.status_lbl.setText(lbl_text)
        self.log.write(lbl_text)

        if self.video_statistics:
            for step in range(len(frame_list)):
                frame_name = frame_list[step]
                image = QImage(str(frame_name))
                for i in range(len(self.video_frame_list)):
                    item = self.video_frame_list[i]
                    if item['frame_name'] == frame_name.name:
                        item['frame'] = image.scaledToWidth(
                            300,
                            Qt.TransformationMode.SmoothTransformation
                        )
                        break
            log_str = f"self.video_frame_list=\n{pp.pformat(self.video_frame_list)}"
            self.log.write(log_str)

        if log_name != "DEBUG":
            for step in range(len(frame_list)):
                frame_name = frame_list[step]
                frame_name.unlink(missing_ok=True)
                self.log.write(f"'{frame_name}' deleted.")

        # Select directory where to save the newly rendered video to

        if str(self.video_id['path']) == ".":
            folder_path = QFileDialog.getExistingDirectory(
                self,
                caption="Select folder to save video",
                dir=str(Path.home()),
                options=QFileDialog.ShowDirsOnly
            )
        else:
            folder_path = QFileDialog.getExistingDirectory(
                self,
                caption="Select folder to save video",
                dir=str(self.video_id['path']),
                options=QFileDialog.ShowDirsOnly
            )

        video_data = str(self.video_id['name'].with_suffix('')) + ".json"
        if folder_path:

            self.video_id['path'] = Path(folder_path)

            self.log.write(f"video_name={video_name}")
            self.log.write(f"video_full_path={video_full_path}")
            self.log.write(f"folder_path={folder_path}")

            video_full_path.move_into(folder_path)

            if log_name != "DEBUG":
                dir_path.rmdir()

            msg = f"Video\n {video_name}\n successful saved in\n {folder_path}"
            QMessageBox.information(self, "Video saved", msg)

            video_data = str(self.video_id['path'] / video_data)

        else:

            msg = f"Video\n {video_name}\n still in cache\n {str(dir_path)}"
            QMessageBox.warning(self, "Video in cache", msg)

            video_data = str(self.video_id['cache'] / video_data)

        try:
            with open(video_data, 'w', encoding="utf-8") as f:
                json.dump(self.video_parameters, f, ensure_ascii=False, indent=4)
        except BaseException as error:
            self.log.error(f"Error ({error}) with saving video data!")

        if self.video_statistics:
            self.show_video_statistics()

        self.video_creation = False
        self.enable_widgets(True)
        self.log.exit("frames_to_video")

    #
    # -----------------------------------------------
    # Load color palettes (for more details see FractalWorker.py)
    # -----------------------------------------------
    #

    def load_color_palettes(self):
        self.log.entry("load_color_palettes()")

        self.cp_list = []
        file = QFile(":/ui/color_palettes.json")

        if file.open(QIODevice.ReadOnly | QIODevice.Text):
            cp_file_data = file.readAll()
            file.close()
            json_doc = QJsonDocument.fromJson(cp_file_data)
            self.cp_list = json_doc.toVariant()
        else:
            self.log.error(f"Loading color palettes: {file.errorString()}!")
            self.log.exit("load_color_palettes")
            return None

        self.log.write(f"self.cp_list=\n{pp.pformat(self.cp_list)}")

        # Filter default color palette
        for cp in self.cp_list:
            if cp['name'] == "Fire & Ice":
                self.log.exit("load_color_palettes")
                return cp

        self.log.exit("load_color_palettes")
        return None

    #
    # -----------------------------------------------
    #

    def new_cp_tab(self, tab_layout):
        self.log.entry("new_cp_tab(tab_layout)")

        spin   = [[None for _ in range(3)] for _ in range(4)]
        vector = [[0.00 for _ in range(3)] for _ in range(4)]

        temp_cp       = copy.copy(self.cp)
        self.bg_color = QColor("black")

        #
        # Build the user interface
        #

        name_lbl   = QLabel("<b>Name of color palette: </b>")
        name_edit  = QLineEdit(self)
        name_edit.setText("New Color Palette")
        layout = QHBoxLayout()
        layout.addWidget(name_lbl)
        layout.addWidget(name_edit)
        tab_layout.addLayout(layout)

        # Input for the 4 vectors

        lbl_str ="<b>Cosine Palette-Method</b><br>"
        lbl_str += "based on Inigo Quilez (https://iquilezles.org/)<br><br>"
        lbl_str += "<b>Parameter input: [R,G,B]</b>"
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
                layout.addWidget(spin[row][column], 0)
                column = column + 1
            tab_layout.addLayout(layout)
            row = row + 1
            self.log.write(f"spin={spin}")

        col_btn = QPushButton("Select background color", self)
        tab_layout.addWidget(col_btn)

        preview_label = QLabel()
        preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview_label.setMinimumSize(300, 300)
        preview_label.setStyleSheet("border: 1px dashed #999;")
        preview_label.setText("Preview window")
        tab_layout.addWidget(preview_label)

        save_btn = QDialogButtonBox.Save
        button_box = QDialogButtonBox(save_btn)
        tab_layout.addWidget(button_box)

        # ----------------------------------------------------------------------

        def vector_to_cp():
            self.cp['name'] = f"{name_edit.text()} (*)"
            for row in range(4):
                for column in range(3):
                    vector[row][column] = spin[row][column].value()
            self.cp['brightnessR'] = vector[0][0]
            self.cp['brightnessG'] = vector[0][1]
            self.cp['brightnessB'] = vector[0][2]
            self.cp['contrastR']   = vector[1][0]
            self.cp['contrastG']   = vector[1][1]
            self.cp['contrastB']   = vector[1][2]
            self.cp['frequencyR']  = vector[2][0]
            self.cp['frequencyG']  = vector[2][1]
            self.cp['frequencyB']  = vector[2][2]
            self.cp['phaseR']      = vector[3][0]
            self.cp['phaseG']      = vector[3][1]
            self.cp['phaseB']      = vector[3][2]

        def preview_cp():

            vector_to_cp()
            R, G, B, A = self.bg_color.getRgb()
            self.cp['bg_R'] = R
            self.cp['bg_G'] = G
            self.cp['bg_B'] = B

            ff    = FractalFrame()
            image = QImage()

            frac_area = {
                'realOrigin' : -1.9,
                'imagOrigin' : -1.2,
                'realWidth'  : 2.43,
                'imagHeight' : 2.43
            }

            orig_image = ff.mandelbrot_frame(frac_area, 100, 250, 250, self.cp)
            image = orig_image.scaledToWidth(
                300,
                Qt.TransformationMode.FastTransformation
            )
            pixmap = QPixmap.fromImage(image)
            preview_label.setPixmap(pixmap)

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
            self.cp['bg_R'] = R
            self.cp['bg_G'] = G
            self.cp['bg_B'] = B
            self.cp_list.append(self.cp)
            self.log.write(f"self.cp_list=\n{pp.pformat(self.cp_list)}")
            self.cp_combo.addItem(self.cp['name'])
            self.is_new_cp = True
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
        button_box.clicked.connect(save_cp)

        self.log.exit("new_cp_tab")

    #
    # -----------------------------------------------
    #

    def parameter_tab(self, tab_layout):
        self.log.entry("parameter_tab(tab_layout)")

        tab_layout.setVerticalSpacing(5)

        # Space within the grid layout

        tab_layout.setHorizontalSpacing(10)
        tab_layout.setVerticalSpacing(10)

        row = 0

        # ----------------------------------------------------------------------

        def back():
            self.log.entry("back()")

            if len(self.history_list) == 0:
                self.history_index = None
                self.log.exit("back")
                return
            elif self.history_index == 0:
                self.log.exit("back")
                return
            elif self.history_index >= len(self.history_list):
                self.history_index = len(self.history_list) - 1
                self.log.exit("back")
                return
            elif self.history_index > 0:
                self.history_index -= 1
                self.repetition = True
                self.repeat_item(self.history_index)

            self.log.exit("back")

        def create_line():
            line = QFrame()
            line.setFrameShape(QFrame.Shape.HLine)
            line.setStyleSheet(" QFrame { height: 1px; } ")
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

            if len(self.history_list) == 0:
                self.history_index = None
                self.log.exit("forward")
                return
            elif self.history_index < len(self.history_list) - 1:
                self.history_index += 1
                self.repetition = True
                self.repeat_item(self.history_index)

            self.log.exit("forward")

        def show_index_color():
            self.log.entry("show_index_color()")

            ratio_diff = abs(self.c_ratio - self.d_ratio)
            self.log.write(f"ratio_diff={ratio_diff}")

            if ratio_diff > 0.5:
                index_color = QColor("red")
                self.log.write("Ratio differences are red!")
            elif ratio_diff > 0.25:
                index_color = QColor("orange")
                self.log.write("Ratio differences are orange!")
            elif ratio_diff > 0.1:
                index_color = QColor("yellow")
                self.log.write("Ratio differences are yellow!")
            else:
                index_color = QColor("green")
                self.log.write("Ratio differences are green!")

            self.index_lbl.setStyleSheet(
                f"background-color: {index_color.name()};"
                "border: 0px;"
            )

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

        self.btn_back  = QPushButton("<")
        self.btn_back.pressed.connect(back)
        tab_layout.addWidget(
            self.btn_back, row, 0, 1, 1,
            Qt.AlignmentFlag.AlignLeft
        )
        self.btn_back.setStyleSheet("padding: 2px 5px;")

        label = QLabel("<b>Complex parameters</b>:", self)
        tab_layout.addWidget(
            label, row, 1, 1, 2,
            Qt.AlignmentFlag.AlignHCenter
        )

        self.btn_forward  = QPushButton(">")
        self.btn_forward.pressed.connect(forward)
        tab_layout.addWidget(
            self.btn_forward, row, 3, 1, 1,
            Qt.AlignmentFlag.AlignRight
        )
        self.btn_forward.setStyleSheet("padding: 2px 5px;")

        row = row + 1

        label = QLabel("<b>Origin of real part</b>:", self)
        tab_layout.addWidget(label, row, 0, 1, 2)

        bottom = self.frac_area['realOrigin']
        top    = self.frac_area['realOrigin'] + self.frac_area['realWidth']
        self.rp_edit = QLineEdit(self)
        self.rp_edit.setText(str(self.const_frac_area['realOrigin']))
        self.rp_edit.setValidator(double_validator(bottom, top, 15))
        self.rp_edit.setFixedWidth(160)
        tab_layout.addWidget(self.rp_edit, row, 2, 1, 2)

        row = row + 1

        label = QLabel("<b>Origin of imag. part</b>:", self)
        tab_layout.addWidget(label, row, 0, 1, 2)

        bottom = self.frac_area['imagOrigin']
        top    = self.frac_area['imagOrigin'] + self.frac_area['imagHeight']
        self.ip_edit = QLineEdit(self)
        self.ip_edit.setText(str(self.const_frac_area['imagOrigin']))
        self.ip_edit.setValidator(double_validator(bottom, top, 15))
        self.ip_edit.setFixedWidth(160)
        tab_layout.addWidget(self.ip_edit, row, 2, 1, 2)

        row = row + 1

        label = QLabel("<b>Width</b>:", self)
        tab_layout.addWidget(label, row, 0, 1, 2)

        bottom = 0.00000000001
        top    = self.frac_area['realWidth']
        self.width_edit = QLineEdit(self)
        self.width_edit.setText(str(self.const_frac_area['realWidth']))
        self.width_edit.setValidator(double_validator(bottom, top, 15))
        self.width_edit.setFixedWidth(160)
        self.width_edit.textChanged.connect(update_complex_ratio)
        tab_layout.addWidget(self.width_edit, row, 2, 1, 2)

        row = row + 1

        label = QLabel("<b>Height</b>:", self)
        tab_layout.addWidget(label, row, 0, 1, 2)

        bottom = 0.00000000001
        top    = self.frac_area['imagHeight']
        self.height_edit = QLineEdit(self)
        self.height_edit.setText(str(self.const_frac_area['imagHeight']))
        self.height_edit.setValidator(double_validator(bottom, top, 15))
        self.height_edit.setFixedWidth(160)
        self.height_edit.textChanged.connect(update_complex_ratio)
        tab_layout.addWidget(self.height_edit, row, 2, 1, 2)

        row = row + 1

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
        tab_layout.addWidget(self.x_dim_spin, row, 1, Qt.AlignmentFlag.AlignHCenter)

        label = QLabel("<b>y-Dim</b>:", self)
        tab_layout.addWidget(label, row, 2, Qt.AlignmentFlag.AlignRight)

        self.y_dim_spin = QSpinBox()
        self.y_dim_spin.setRange(500, 10000)
        self.y_dim_spin.setSingleStep(1)
        self.y_dim_spin.valueChanged.connect(update_draw_ratio)
        tab_layout.addWidget(self.y_dim_spin, row, 3, Qt.AlignmentFlag.AlignHCenter)

        row = row + 1

        # Build combo box for drawing dimensions
        self.dd_combo = QComboBox()
        for value in self.sel_draw_dim.values():
            self.dd_combo.addItem(value)
        self.dd_combo.currentTextChanged.connect(self.dd_text_changed)
        self.dd_combo.setCurrentIndex(0)
        tab_layout.addWidget(self.dd_combo, row, 0, 1, 4)
        self.dd_combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        row = row + 1

        tab_layout.addWidget(create_line(), row, 0, 1, 4)

        row = row + 1

        # Build ratio index

        label = QLabel("<b>Ratio index</b>:", self)
        tab_layout.addWidget(label, row, 0, 1, 2, Qt.AlignmentFlag.AlignLeft)

        self.index_lbl = QLabel("")
        self.index_lbl.setAttribute(Qt.WA_TransparentForMouseEvents)
        tab_layout.addWidget(self.index_lbl, row, 2, 1, 2)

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
        tab_layout.addWidget(
            self.cp_combo, row, 2, 1, 2)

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
            "border: 0px;"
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
            "border: 0px;"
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
        self.stop_pbtn.clicked.connect(self.stop_calculation)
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

        row = row + 1

        tab_layout.addWidget(create_line(), row, 0, 1, 4)

        row = row + 1

        toggle_layout = QHBoxLayout()

        # "Show/Hide fractal window" button
        self.toggle_btn = QPushButton("Show/Hide fractal window")
        self.toggle_btn.clicked.connect(self.toggle_fractal_window)
        toggle_layout.addWidget(self.toggle_btn)

        # "Quit" button
        self.quit_btn = QPushButton("Quit application")
        self.quit_btn.clicked.connect(self.end_app)
        toggle_layout.addWidget(self.quit_btn)

        tab_layout.addLayout(toggle_layout, row, 0, 1, tab_layout.columnCount())

        row = row + 1

        tab_layout.addWidget(create_line(), row, 0, 1, 4)

        """
        container = QWidget()
        container.setLayout(self.main_layout)
        self.setCentralWidget(container)

        self.adjustSize()
        self.setMaximumSize(self.sizeHint())
        """

        self.log.exit("parameter_tab")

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

        self.rp_edit.setText(str(self.const_frac_area['realOrigin']))
        self.ip_edit.setText(str(self.const_frac_area['imagOrigin']))
        self.width_edit.setText(str(self.const_frac_area['realWidth']))
        self.height_edit.setText(str(self.const_frac_area['imagHeight']))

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
            "border: 0px;"
            "padding: 5px;"
            "background-color: green;"
            "color: white"
        )
        self.julia_lbl.setStyleSheet(
            "font-weight: bold;"
            "border: 0px;"
            "padding: 5px;"
            "background-color: red;"
            "color: white"
        )

        self.start()

        self.log.write("reset")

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

        self.cache_dir = user_cache_path(APP_NAME, "OdysseusLSe")

        self.is_new_cp           = False
        self.fractal_calculation = False
        self.video_creation      = False
        self.video_statistics    = False

        # ASCII lifesign for rendering
        self.lifesign = [
            '>       RENDERING       <',
            ' >      RENDERING      < ',
            '  >     RENDERING     <  ',
            '   >    RENDERING    <   ',
            '    >   RENDERING   <.   ',
            '     >  RENDERING  <     ',
            '      > RENDERING <      ',
            '       >RENDERING<       ',
            '        RENDERING        ',
            '       <RENDERING>       ',
            '      < RENDERING >      ',
            '     <  RENDERING  >     ',
            '    <   RENDERING   >    ',
            '   <    RENDERING    >   ',
            '  <     RENDERING     >  ',
            ' <      RENDERING      > ',
            '<       RENDERING       >'
        ]

        self.max_cpus = mp.cpu_count() - 1

        # Default coordinates of the fractal (HD ratio)
        self.frac_area = {
            'realOrigin' : -2.6,
            'imagOrigin' : -1.2,
            'realWidth'  : 4.33,
            'imagHeight' : 2.43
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
        self.cp = copy.copy(self.load_color_palettes())
        self.default_cp = copy.copy(self.cp)
        self.log.write(f"self.cp=\n{pp.pformat(self.cp)}")

        # Video defaults
        self.video_id = {
            'name'  : Path("."),
            'cache' : Path("."),
            'path'  : Path(".")
        }

        # Flag initial calculation as a repetition
        self.repetition = True

        self.log.exit("set_default_values")

    #
    # -----------------------------------------------
    #

    def show_history(self):
        self.log.entry("show_history")

        parent_rect = self.frameGeometry()
        x = parent_rect.right() + 5
        y = parent_rect.top()
        self.fh.show_history_list(self.history_list, x, y)

        if self.fh.repeat():
            item = self.fh.item_of_history()
            self.log.write(f"item={item}")
            self.repeat_item(item)
        elif self.fh.history_clear():
            self.history_list.clear()

        self.log.write("show_history")

    #
    # -----------------------------------------------
    #

    def show_readme(self):
        self.log.entry("show_readme")

        self.read_dialog = QDialog(self)
        self.read_dialog.setWindowTitle("Readme")
        self.read_dialog.resize(1000, 600)
        # Makes the dialog modal without blocking the TSM subsystem
        self.read_dialog.setWindowModality(Qt.WindowModality.ApplicationModal)

        layout = QVBoxLayout(self.read_dialog)

        self.browser = QWebEngineView()
        layout.addWidget(self.browser)

        html_path = Path(__file__).resolve().parent / "README.html"

        local_url = QUrl.fromLocalFile(str(html_path))
        self.browser.load(local_url)

        QBtn = (QDialogButtonBox.Ok)
        button_box = QDialogButtonBox(QBtn)
        layout.addWidget(button_box)
        button_box.accepted.connect(self.read_dialog.accept)

        # Show dialog

        self.read_dialog.setMinimumSize(self.read_dialog.sizeHint())
        self.read_dialog.exec()

        self.log.exit("show_readme")

    #
    # -----------------------------------------------
    #

    def show_rendering_progress(self, completed):
        self.log.entry(f"show_rendering_progress({completed})")

        self.progress_bar.setValue(completed)
        self.status_lbl.setText(f"{self.lifesign[completed % len(self.lifesign)]}")

        self.log.exit("show_rendering_progress")

    #
    # -----------------------------------------------
    #

    def show_frame(self, frame_number):
        self.log.entry(f"show_frame({frame_number})")

        frame_number -= 1
        frame_string = f"frame_{frame_number:05d}.jpg"
        self.log.write(f"frame_string={frame_string}")

        item = {}

        for i in range(len(self.video_frame_list)):
            item = self.video_frame_list[i]
            if item['frame_name'] == frame_string:
                self.log.write(f"item['frame_name']='{item['frame_name']}'")
                break

        self.frame_window = QLabel()
        self.frame_window.setPixmap(QPixmap.fromImage(item['frame']))
        self.frame_window.setWindowFlags(
            Qt.WindowType.Window |
            Qt.WindowType.CustomizeWindowHint |
            Qt.WindowType.WindowCloseButtonHint
        )
        self.frame_window.adjustSize()
        self.frame_window.setWindowTitle(frame_string)
        self.frame_window.show()

        self.log.exit("show_frame")

    #
    # -----------------------------------------------
    #

    def show_video_statistics(self):
        self.log.entry("show_video_statistics()")

        colors = ['b', 'g', 'r', 'c', 'm', 'y', 'k', 'w']

        # Two rows, one column, and synchronized x
        fig, (plot, ax2) = plt.subplots(2, 1, sharex=True)

        toolbar = fig.canvas.manager.toolbar
        if toolbar is not None:
            # Possible names: 'Home', 'Back', 'Forward', 'Pan', 'Zoom',
            # 'Subplots', 'Save'
            for action in toolbar.actions():
                #print(f"action.text={action.text()}")
                if action.text() in ['Back', 'Forward', 'Subplots', 'Customize']:
                    toolbar.removeAction(action)

        #ax2 = plot.twinx()

        #plot.set_zorder(ax2.get_zorder() + 1)
        #plot.patch.set_visible(False)

        pid_list = []
        for item in self.video_frame_list:
            pid = item['mp_pid']
            if pid not in pid_list:
                pid_list.append(pid)

        loop = 0
        for pid in pid_list:

            x0_values = []
            y1_values = []
            y2_values = []

            for i in range(len(self.video_frame_list)):
                item = self.video_frame_list[i]
                if item['mp_pid'] == pid:
                    stripped_name = int((re.search(r"\d+", item['frame_name'])).group())
                    x0_values.append(stripped_name+1)
                    y1_values.append(item['calc_time'])
                    y2_values.append(item['iter_limit'])

            plot.bar(
                x0_values,
                y1_values,
                width=0.3,
                label=f"process {loop+1} (calculation time)",
                color=colors[loop % len(colors)],
                picker=True
            )
            # Disable coordinates view
            plot.format_coord = lambda x, y: ""

            ax2.plot(
                x0_values,
                y2_values,
                marker='o',
                linestyle='None',
                label=f"process {loop+1} (iteration limit)",
                color=colors[loop % len(colors)]
            )
            # Disable coordinates view
            ax2.format_coord = lambda x, y: ""

            loop += 1

        def on_pick(event):
            self.log.entry("on_pick(event)")
            artist = event.artist
            if isinstance(artist, Rectangle):
                frame_number = round(artist.get_x() + artist.get_width() / 2)
                self.show_frame(frame_number)
            self.log.exit("on_pick")

        fig.canvas.mpl_connect("pick_event", on_pick)

        ax2.set_yscale('log')

        ax2.set_xlabel("Frame")
        plot.set_ylabel('Seconds')
        ax2.set_ylabel('Iteration limit')

        plot.set_title("Calculation time and iteration limit of frame 'x'")

        plot.legend(loc="best")
        ax2.legend(loc="best")

        plot.grid(True, linestyle="--", alpha=0.6)
        ax2.grid(True, which="both", linestyle="--", alpha=0.6)

        plt.tight_layout()
        plt.show()

        self.log.exit("show_video_statistics")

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
            'realOrigin': ro,
            'imagOrigin': io,
            'realWidth' : rw,
            'imagHeight': ih
        }
        self.log.write(f"self.frac_area={self.frac_area}")

        self.draw_dim = {
            'width' : xd,
            'height': yd
        }
        self.log.write(f"self.draw_dim={self.draw_dim}")

        self.trigger_calculation()
        self.log.exit("start")

    #
    # -----------------------------------------------
    #

    def stop_calculation(self):
        self.log.entry("stop_calculation()")

        if self.fractal_calculation:
            self.fw.stop_calculation()

        if self.video_creation:
            self.stop_video_creation = True
            self.worker.stop()

        self.log.exit("stop_calculation")

    #
    # -----------------------------------------------
    #

    def threadlog(self, mp_pid, log_string):
        self.log.entry(f"threadlog({mp_pid},'{log_string}')")

        pylog.debug(f"{log_string} <-- Log from mp {mp_pid}")

        self.log.exit("threadlog")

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

    def toggle_theme(self):
        self.log.entry("toggle_theme()")

        current_theme = app.styleHints().colorScheme()

        if current_theme == Qt.ColorScheme.Light:
            app.styleHints().setColorScheme(Qt.ColorScheme.Dark)
        else:
            app.styleHints().setColorScheme(Qt.ColorScheme.Light)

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

    def update_mac_status_bar(self, action):
        self.log.entry("update_mac_status_bar")

        if action and action.statusTip():
            self.log.write(f"action.statusTip()={action.statusTip()}")
            self.status_lbl.setText(action.statusTip())
        else:
            self.status_bar.clearMessage()

        self.log.write("update_mac_status_bar")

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

            self.rp_edit.setText(str(self.frac_area['realOrigin']))
            self.ip_edit.setText(str(self.frac_area['imagOrigin']))
            self.width_edit.setText(str(self.frac_area['realWidth']))
            self.height_edit.setText(str(self.frac_area['imagHeight']))

            self.x_dim_spin.setValue(self.draw_dim['width'])
            self.y_dim_spin.setValue(self.draw_dim['height'])

            # Adapt range of progress bar to current y-dimension of drawing
            self.progress_bar.setRange(0, self.draw_dim['height'])

            self.iter_lim_spin.setValue(self.iter_lim)

            if self.current_frac_set == "Mandelbrot":
                self.mandel_lbl.setStyleSheet(
                    "font-weight: bold;"
                    "border: 0px;"
                    "padding: 5px;"
                    "background-color: green;"
                    "color: white"
                )
                self.julia_lbl.setStyleSheet(
                    "font-weight: bold;"
                    "border: 0px;"
                    "padding: 5px;"
                    "background-color: red;"
                    "color: white"
                )
            else:
                self.mandel_lbl.setStyleSheet(
                    "font-weight: bold;"
                    "border: 0px;"
                    "padding: 5px;"
                    "background-color: red;"
                    "color: white"
                )
                self.julia_lbl.setStyleSheet(
                    "font-weight: bold;"
                    "border: 0px;"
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
        max_iter_edit = []
        grab_btn      = []

        # ----------------------------------------------------------------------

        def create_line():
            line = QFrame()
            line.setFrameShape(QFrame.Shape.HLine)
            line.setStyleSheet(" QFrame { height: 1px; } ")
            return line

        def grab(item):
            frac_area, dd, iter_lim, fd, jc = self.fw.get_parameters()
            rp_edit[item].setText(str(frac_area['realOrigin']))
            ip_edit[item].setText(str(frac_area['imagOrigin']))
            width_edit[item].setText(str(frac_area['realWidth']))
            height_edit[item].setText(str(frac_area['imagHeight']))
            max_iter_edit[item].setText(str(iter_lim))

            dd_width.setText(str(dd['width']))
            dd_height.setText(str(dd['height']))

        def input_area():

            title.append(QLabel("<b>First Mandelbrot set</b>", self))
            title.append(QLabel("<b>Last Mandelbrot set</b>", self))

            for loop in range(0, 2, 1):
                self.log.write(f"loop={loop}")

                grid = QGridLayout()

                title[loop].setAlignment(Qt.AlignmentFlag.AlignCenter)
                tab_layout.addWidget(title[loop])

                label = QLabel("<b>Origin of real part</b>:", self)
                bottom = self.frac_area['realOrigin']
                top    = self.frac_area['realOrigin'] + self.frac_area['realWidth']
                rp_edit.append(QLineEdit(self))
                rp_edit[loop].setText(str(self.const_frac_area['realOrigin']))
                rp_edit[loop].setValidator(QDoubleValidator(bottom, top, 15))
                grid.addWidget(label, 0, 0)
                grid.addWidget(rp_edit[loop], 0, 1)

                label = QLabel("<b>Origin of imag. part</b>:", self)
                bottom = self.frac_area['imagOrigin']
                top    = self.frac_area['imagOrigin'] + self.frac_area['imagHeight']
                ip_edit.append(QLineEdit(self))
                ip_edit[loop].setText(str(self.const_frac_area['imagOrigin']))
                ip_edit[loop].setValidator(QDoubleValidator(bottom, top, 15))
                grid.addWidget(label, 1, 0)
                grid.addWidget(ip_edit[loop], 1, 1)

                label = QLabel("<b>Width</b>:", self)
                bottom = 0.00000000001
                top    = self.frac_area['realWidth']
                width_edit.append(QLineEdit(self))
                width_edit[loop].setText(str(self.const_frac_area['realWidth']))
                width_edit[loop].setValidator(QDoubleValidator(bottom, top, 15))
                grid.addWidget(label, 2, 0)
                grid.addWidget(width_edit[loop], 2, 1)

                label = QLabel("<b>Height</b>:", self)
                bottom = 0.00000000001
                top    = self.frac_area['imagHeight']
                height_edit.append(QLineEdit(self))
                height_edit[loop].setText(str(self.const_frac_area['imagHeight']))
                height_edit[loop].setValidator(QDoubleValidator(bottom, top, 15))
                grid.addWidget(label, 3, 0)
                grid.addWidget(height_edit[loop], 3, 1)

                label = QLabel("<b>Maximum iterations</b>:", self)
                bottom = 100
                top    = 5000
                max_iter_edit.append(QLineEdit(self))
                max_iter_edit[loop].setText(str(self.const_iter_lim))
                max_iter_edit[loop].setValidator(QIntValidator(bottom, top))
                grid.addWidget(label, 4, 0)
                grid.addWidget(max_iter_edit[loop], 4, 1)

                tab_layout.addLayout(grid)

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

        temp_cp = copy.copy(self.cp)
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

        iter_log = QCheckBox("Adapt iteration by log")
        iter_log.setChecked(False)
        # self.video_statistics = False
        check_layout.addWidget(iter_log)
        iter_log.setEnabled(False)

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

        def start_clicked():
            self.log.write("ok_clicked")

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
            iter_lim.append(int(max_iter_edit[0].text()))
            iter_lim.append(int(max_iter_edit[1].text()))

            if statistics.isChecked():
                self.video_statistics = True
                self.log.write("self.video_statistics=True")
            else:
                self.video_statistics = False
                self.log.write("self.video_statistics=False")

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

            self.cp = copy.copy(temp_cp)

            self.create_video()

        # ----------------------------------------------------------------------

        self.reset_vbtn.clicked.connect(self.reset)
        self.stop_vbtn.clicked.connect(self.stop_calculation)
        self.start_vbtn.clicked.connect(start_clicked)

        self.log.exit("video_tab")

#
# -----------------------------------------------
# The application runs until the window will be closed
# -----------------------------------------------
#

if __name__ == "__main__":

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

    if OS_NAME == "Darwin":
        path_2_icon = APP_M_ICON
    elif OS_NAME == "Windows":
        path_2_icon = APP_W_ICON
    elif OS_NAME == "Linux":
        path_2_icon = APP_L_ICON

    try:
        app.setWindowIcon(QIcon(path_2_icon))
    except Exception:
        print("Cannot load application icon!")

    win = MainWindow(path_2_icon)
    win.show()
    win.setFocus()

    sys.exit(app.exec())
