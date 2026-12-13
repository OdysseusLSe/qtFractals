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

import copy
import math
import multiprocessing
import queue
import time

import numpy as np

from multiprocessing import Pool, Manager
# from pathlib import Path

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QImage

from Logging import Logging


#
# -----------------------------------------------
#

def fc_mandelbrot_frame(args):
    parameters, log_queue = args

    calc_time  = 0.0
    start_time = time.time()

    no_name = ""

    mp_pid = multiprocessing.current_process().pid

    step, frac_area, iter_limit, dd_width, dd_height, cp, dir_path = parameters

    log = Logging("FrameCreator[]")
    log_queue.put((
        mp_pid,
        log.entry("fc_mandelbrot_frame(parameters)"),
        no_name,
        iter_limit,
        calc_time
    ))

    frac_area = copy.copy(frac_area)

    x_step = frac_area['realWidth'] / dd_width
    y_step = frac_area['imagHeight'] / dd_height
    real_origin = frac_area['realOrigin']
    imag_origin = frac_area['imagOrigin']

    pixels = np.empty((dd_height, dd_width, 4), dtype=np.uint8)
    pixels[:, :, 0] = cp['bg_R']
    pixels[:, :, 1] = cp['bg_G']
    pixels[:, :, 2] = cp['bg_B']
    pixels[:, :, 3] = 255

    real_parts = real_origin + np.arange(dd_width) * x_step
    rows_per_chunk = min(16, dd_height)

    for row_start in range(0, dd_height, rows_per_chunk):

        row_end = min(row_start + rows_per_chunk, dd_height)
        imag_parts = (
            imag_origin + np.arange(row_start, row_end) * y_step
        )[:, np.newaxis]
        shape = (row_end - row_start, dd_width)

        z_real = np.zeros(shape, dtype=np.float64)
        z_imag = np.zeros(shape, dtype=np.float64)
        active = np.ones(shape, dtype=bool)
        escape_iterations = np.zeros(shape, dtype=np.int32)
        escape_values = np.zeros(shape, dtype=np.float64)

        for iteration in range(iter_limit):
            real_squared = z_real * z_real
            imag_squared = z_imag * z_imag
            next_real = real_squared - imag_squared + real_parts
            next_imag = 2.0 * z_real * z_imag + imag_parts
            magnitude_squared = next_real * next_real + next_imag * next_imag

            escaped = active & (magnitude_squared > 4.0)
            escape_iterations[escaped] = iteration
            escape_values[escaped] = magnitude_squared[escaped]

            np.copyto(z_real, next_real, where=active)
            np.copyto(z_imag, next_imag, where=active)
            active &= ~escaped
            if not active.any():
                break

        escaped = escape_values > 0.0
        if escaped.any():
            values = np.sqrt(escape_values[escaped])
            smoothed = (
                escape_iterations[escaped] + 1
                - np.log(np.log(values)) / math.log(2.0)
            )
            velocity = smoothed / 40.0

            for channel, pixel_channel in zip(('R', 'G', 'B'), range(3)):
                brightness = cp[f'brightness{channel}']
                contrast   = cp[f'contrast{channel}']
                frequency  = cp[f'frequency{channel}']
                phase      = cp[f'phase{channel}']
                raw_values = 255 * (
                    brightness
                    + contrast * np.cos(
                        2.0 * math.pi * (frequency * velocity + phase)
                    )
                )
                colors = np.clip(np.trunc(raw_values), 0, 255).astype(np.uint8)
                chunk = pixels[row_start:row_end, :, pixel_channel]
                chunk[escaped] = colors

    image = QImage(
        pixels.data,
        dd_width,
        dd_height,
        pixels.strides[0],
        QImage.Format.Format_RGBA8888
    )

    name = f"frame_{step:05d}.jpg"
    frame_full_path = dir_path.joinpath(name)
    result = image.save(str(frame_full_path), None, 100)

    calc_time = time.time() - start_time
    log_queue.put((
        mp_pid,
        log.write(f"'{name}' in {calc_time} seconds calculated."),
        no_name,
        iter_limit,
        calc_time
    ))

    if result:
        log_queue.put((
            mp_pid,
            log.write(f"'{name}' successful saved."),
            name,
            iter_limit,
            calc_time
        ))
    else:
        log_queue.put((
            mp_pid,
            log.warning(f"'{name}' not saved!"),
            no_name,
            iter_limit,
            calc_time
        ))

    log_queue.put((
        mp_pid,
        log.exit("fc_mandelbrot_frame"),
        no_name,
        iter_limit,
        calc_time
    ))


#
# -----------------------------------------------
#

class FrameCreator(QObject):

    # Signal for logging
    threadlog = Signal(int, str)

    # Signal for progress of frac calculation
    progress = Signal(int)
    newframe = Signal(str, int,  int, float)

    # Signal to show finished calculation result
    finished = Signal(int)

    def __init__(self, parameters, cpu_s):
        super().__init__()

        self.mp_pid = multiprocessing.current_process().pid

        self.log = Logging("FrameCreator")
        self.threadlog.emit(
            self.mp_pid,
            self.log.entry(f"__init__(parameters,{cpu_s})")
        )

        self.parameters = parameters
        self.cpu_s      = cpu_s

        self.stop_frame_creation = False

        self.threadlog.emit(
            self.mp_pid,
            self.log.exit("__init__")
        )

    #
    # -----------------------------------------------
    #

    def create_frames(self):
        self.threadlog.emit(self.mp_pid, self.log.entry("create_frames()"))

        completed = 0

        if not self.stop_frame_creation:

            with Manager() as manager:
                log_queue = manager.Queue()

                tasks = [(params, log_queue) for params in self.parameters]

                pool = Pool(self.cpu_s)
                try:

                    new_frame = pool.imap_unordered(fc_mandelbrot_frame, tasks)

                    while completed < len(tasks):

                        # Resend all signals/logs to parent.
                        while not log_queue.empty():
                            try:
                                mp_pid, msg, name, iter_limit, time = log_queue.get_nowait()
                                self.threadlog.emit(mp_pid, msg)
                                if name != "":
                                    self.newframe.emit(
                                        name,
                                        mp_pid,
                                        iter_limit,
                                        time
                                    )
                            except queue.Empty:
                                break

                        # Check if a new frame has been finished or wait for 50
                        # milliseconds for next new frame. If not continue the
                        # while loop: for potential stop and new/pendig
                        # signals/logs.
                        try:
                            new_frame.next(timeout=0.05)
                            completed += 1
                            self.progress.emit(completed)
                        except multiprocessing.TimeoutError:
                            pass

                        # Check if parent/user trigerred a stop.
                        if self.stop_frame_creation:
                            pool.terminate()
                            break

                    else:
                        # No while-break
                        pool.close()

                finally:

                    pool.join()

                    # Empty pending signals/logs
                    while not log_queue.empty():
                        mp_pid, msg, name, iter_limit, time = log_queue.get_nowait()
                        self.threadlog.emit(mp_pid, msg)
                        if name != "":
                            self.newframe.emit(
                                name,
                                mp_pid,
                                iter_limit,
                                time
                            )

        self.finished.emit(completed)
        self.threadlog.emit(self.mp_pid, self.log.exit("create_frames"))

    #
    # -----------------------------------------------
    # Super widget informs the worker that calculation has to be stopped
    # -----------------------------------------------
    #

    def stop(self):
        self.threadlog.emit(self.mp_pid, self.log.entry("stop"))

        self.stop_frame_creation = True

        self.threadlog.emit(self.mp_pid, self.log.exit("stop"))
