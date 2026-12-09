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

import logging as pylog

#
#  -----------------------------------------------
#


class Logging():

    def __init__(self, class_name):
        self.class_name     = class_name
        self.output_string  = ""
        self.n              = 16  # minimum space

    def build_output(self):
        self.output_string = f"{self.class_name}: "

    def entry(self, info):
        self.build_output()
        log_string = self.output_string.ljust(self.n) + "->-" + info
        pylog.debug(log_string)
        return log_string

    def error(self, info):
        self.build_output()
        log_string = self.output_string.ljust(self.n) + "-E-" + info
        pylog.debug(log_string)
        return log_string

    def exit(self, info):
        self.build_output()
        log_string = self.output_string.ljust(self.n) + "-<-" + info + "()"
        pylog.debug(log_string)
        return log_string

    def warning(self, info):
        self.build_output()
        log_string = self.output_string.ljust(self.n) + "-W-" + info
        pylog.debug(log_string)
        return log_string

    def write(self, info):
        self.build_output()
        log_string = self.output_string.ljust(self.n) + "---" + info
        pylog.debug(log_string)
        return log_string
