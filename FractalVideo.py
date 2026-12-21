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

import cv2
import copy
import json
import re
import time

import logging as pylog
import matplotlib.pyplot as plt
import pprint as pp


from matplotlib.patches import Rectangle
from pathlib import Path
from platformdirs import user_cache_path

from PySide6.QtCore import QObject, Qt, QThread
from PySide6.QtGui import QFontDatabase, QImage, QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QLabel,
    QMessageBox,
    QVBoxLayout
)
from FrameCreator import FrameCreator

from Logging import Logging


#
# -----------------------------------------------
#

class FractalVideo(QObject):

    def __init__(
        self,
        parent_window,
        APP_NAME,
        video_statistics,
        iter_lim_lg
    ):
        super().__init__()

        self.log = Logging("FractalVideo")
        self.log.entry("__init__(parent_window)")

        self.pw = parent_window
        self.an = APP_NAME
        self.cd = user_cache_path(APP_NAME, "OdysseusLSe")
        self.vs = video_statistics
        self.lg = iter_lim_lg
        self.stop_frame_creation = False

        # Video defaults
        self.video_id = {
            'name'  : Path("."),
            'cache' : Path("."),
            'path'  : Path(".")
        }

        # ASCII lifesign for rendering
        self.lifesign = [
            '>         RENDERING         <',
            ' >        RENDERING        < ',
            '  >       RENDERING       <  ',
            '   >      RENDERING      <   ',
            '    >     RENDERING     <    ',
            '     >    RENDERING    <     ',
            '      >   RENDERING   <.     ',
            '       >  RENDERING  <       ',
            '        > RENDERING <        ',
            '         >RENDERING<         ',
            '          RENDERING          ',
            '         <RENDERING>         ',
            '        < RENDERING >        ',
            '       <  RENDERING  >       ',
            '      <   RENDERING   >      ',
            '     <    RENDERING    >     ',
            '    <     RENDERING     >    ',
            '   <      RENDERING      >   ',
            '  <       RENDERING       >  ',
            ' <        RENDERING.       > ',
            '<         RENDERING         >'
        ]

        self.log.exit("__init__")

    #
    # -----------------------------------------------
    #

    def create_video(self, video_parameters):
        self.log.entry("create_video")

        self.video_parameters = copy.deepcopy(video_parameters)

        real_part     = self.video_parameters['rp']
        imag_part     = self.video_parameters['ip']
        width         = self.video_parameters['w']
        height        = self.video_parameters['h']
        iter_lim      = self.video_parameters['il']
        dd_width      = self.video_parameters['ddw']
        dd_height     = self.video_parameters['ddh']
        color_palette = self.video_parameters['cp']
        fps           = self.video_parameters['fps']
        sec           = self.video_parameters['sec']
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

        iter_lim_list = []
        if not self.lg:
            if iter_lim[0] == iter_lim[1]:
                iter_step = 0
            else:
                iter_step = (iter_lim[1] - iter_lim[0]) / num_of_frames
            for step in range(num_of_frames):
                value = int(iter_lim[0] + step * iter_step)
                iter_lim_list.append(value)

        # Create cache directory for video
        dir_time = time.time()
        dir_path = self.cd.joinpath(f"{self.an}.video-{dir_time}")
        try:
            dir_path.mkdir(exist_ok=True, parents=True)
        except BaseException as error:
            self.log.error(f"Directory for video frames ({error})!")
            self.log.exit("create_video")
            return

        # Base for video rendering is built

        self.video_id['name']  = Path(f"{self.an}-{dir_time}.mp4")
        self.video_id['cache'] = dir_path

        self.pw.enable_widgets(False)

        # Preparations for the forthcoming for-loop
        self.pw.progress_bar.setRange(0, num_of_frames)
        self.pw.progress_bar.setValue(0)
        self.pw.status_lbl.setText(self.lifesign[0])

        #
        # Start calculation of frames and rendering of video
        #

        self.frac_area_list = []
        frame_parameters = []
        for step in range(num_of_frames):

            factor = ease_data[step]

            current_width  = width[0]  + (width[1]  - width[0])  * factor
            current_height = height[0] + (height[1] - height[0]) * factor

            current_cr = cr_start + (cr_end - cr_start) * factor
            current_ci = ci_start + (ci_end - ci_start) * factor

            if self.lg:
                # Use logarithm to adapt the iteration limit
                current_il = iter_lim[0] + int((iter_lim[1] - iter_lim[0]) * factor)
            else:
                current_il = iter_lim_list[step]

            frac_area = {
                'r_origin': current_cr - current_width  / 2,
                'i_origin': current_ci - current_height / 2,
                'r_width' : current_width,
                'i_height': current_height
            }
            self.frac_area_list.append(frac_area)
            frame_parameters.append((
                step, frac_area, current_il, dd_width, dd_height, cp, dir_path
            ))

        # Create thread and worker
        self.thread = QThread()
        self.worker = FrameCreator(frame_parameters, cpu)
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
            self.pw.fw.realtime_update(image, frame_name)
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

        num_of_frames = len(frame_list)
        for step in range(num_of_frames):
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

        lbl_text = f"{num_of_frames} frames rendered in {video_time} seconds."
        self.pw.status_lbl.setText(lbl_text)
        self.log.write(lbl_text)

        if self.vs:
            for step in range(num_of_frames):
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
                self.pw,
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
            QMessageBox.information(self.pw, "Video saved", msg)

            video_data = str(self.video_id['path'] / video_data)

        else:

            msg = f"Video\n {video_name}\n still in cache\n {str(dir_path)}"
            QMessageBox.warning(self.pw, "Video in cache", msg)

            video_data = str(self.video_id['cache'] / video_data)

        try:
            with open(video_data, 'w', encoding="utf-8") as f:
                json.dump(self.video_parameters, f, ensure_ascii=False, indent=4)
        except BaseException as error:
            self.log.error(f"Error ({error}) with saving video data!")

        if self.vs:
            self.show_video_statistics()

        self.pw.enable_widgets()
        self.log.exit("frames_to_video")

    #
    # -----------------------------------------------
    #

    def show_frame(self, frame_number):
        self.log.entry(f"show_frame({frame_number})")

        frame_number -= 1
        frame_string = f"frame_{frame_number:05d}.jpg"
        self.log.write(f"frame_string={frame_string}")

        item = {}

        self.frame_window = QDialog()
        layout = QVBoxLayout()

        ro = self.frac_area_list[frame_number]['r_origin']
        io = self.frac_area_list[frame_number]['i_origin']
        rw = self.frac_area_list[frame_number]['r_width']
        ih = self.frac_area_list[frame_number]['i_height']

        for i in range(len(self.video_frame_list)):
            item = self.video_frame_list[i]
            if item['frame_name'] == frame_string:
                self.log.write(f"item['frame_name']='{item['frame_name']}'")
                break

        frame_text  = f"Origin (real) .........: {ro}<br>"
        frame_text += f"Origin (imag) .........: {io}<br>"
        frame_text += f"Dimension (width) .....: {rw}<br>"
        frame_text += f"Dimension (height) ....: {ih}<br>"
        frame_text += f"Iteration limit .......: {item['iter_limit']}<br>"
        frame_text += f"Calculation time (sec).: {item['calc_time']}"

        fixed_font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        fixed_font.setPointSize(10)

        frame_text_label = QLabel(frame_text)
        frame_text_label.setFont(fixed_font)
        layout.addWidget(frame_text_label)

        frame_label  = QLabel()
        frame_label.setPixmap(QPixmap.fromImage(item['frame']))
        frame_label.setWindowFlags(
            Qt.WindowType.Window |
            Qt.WindowType.CustomizeWindowHint |
            Qt.WindowType.WindowCloseButtonHint
        )
        frame_label.adjustSize()
        layout.addWidget(frame_label)

        self.frame_window.setLayout(layout)

        title = f"Frame: {frame_number+1} / {len(self.video_frame_list)}"
        self.frame_window.setWindowTitle(title)
        self.frame_window.setFixedSize(self.frame_window.sizeHint())
        self.frame_window.show()

        self.log.exit("show_frame")

    #
    # -----------------------------------------------
    #

    def show_rendering_progress(self, completed):
        self.log.entry(f"show_rendering_progress({completed})")

        self.pw.progress_bar.setValue(completed)
        lbl_text = f"{self.lifesign[completed % len(self.lifesign)]}"
        self.pw.status_lbl.setText(lbl_text)

        self.log.exit("show_rendering_progress")

    #
    # -----------------------------------------------
    #

    def show_video_statistics(self):
        self.log.entry("show_video_statistics()")

        colors = ['b', 'g', 'r', 'c', 'm', 'y', 'k', 'w']

        # Two rows, one column, and synchronized x
        fig, (plot, ax2) = plt.subplots(2, 1, sharex=True)

        # Build statistics window title
        fps = self.video_parameters['fps']
        sec = self.video_parameters['sec']
        calc_time = self.video_parameters['time']
        title  = f"# of frames: {fps * sec} (FPS={fps} x {sec} sec) / "
        title += f"overall time: {calc_time} sec"
        fig.canvas.manager.set_window_title(title)

        toolbar = fig.canvas.manager.toolbar
        if toolbar is not None:
            # Possible names: 'Home', 'Back', 'Forward', 'Pan', 'Zoom',
            #                 'Subplots', 'Save'
            for action in toolbar.actions():
                if action.text() in ['Back', 'Forward', 'Subplots', 'Customize']:
                    toolbar.removeAction(action)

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
                    stripped_name = int(
                        (re.search(r"\d+", item['frame_name'])).group()
                    )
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

        #ax2.set_yscale('log')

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

    def stop(self):
        self.log.entry("stop()")

        self.worker.stop()

        self.log.exit("stop")

    #
    # -----------------------------------------------
    #

    def threadlog(self, mp_pid, log_string):
        self.log.entry(f"threadlog({mp_pid},'{log_string}')")

        pylog.debug(f"{log_string} <-- Log from mp {mp_pid}")

        self.log.exit("threadlog")
