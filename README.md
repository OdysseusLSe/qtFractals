# qtFractals

App to calculate fractals with Python and Qt (PySide6). The following text and
images are based on qtFractals v2.261224.1.

## Introduction

This app calculates fractal sets. It provides features like

- "zoom-in" in a fractal via cursor,
- "zoom-in" / "zoom-out" via specific input coordinates,
- define the area of the calculated set,
- define the value of iteration for the fractal formula,
- create zoom-in / zoom-out video
- video rendering may be run in parallel
- history: every fractal calculation will be stored
- providing pre-defined drawing dimensions,
- switching from Mandelbrot set to Julia set,
- saving the calculated result in a file,
- change the color palette (providing pre-defined color palettes)
- provide detailled statistics of each video frame
- ...

This program is free software: you can redistribute it and/or modify
it under the terms of the
[Apache 2.0 license](http://www.apache.org/licenses/LICENSE-2.0) as
published.

## "Main" tab, "Video" tab, and "New color palette" tab

Above of each tab you see the toolbar (icons for quick actions):

<!-- ![Toolbar](docs/toolbar.png) --> <img src="docs/toolbar.png" alt=Toolbar" style="width:90%; height:auto;">

The screenshots below show the three tabs of the main window:

<!-- ![Main tab / Video tab / New color palette tab](docs/mvn_trans.png) --> <img src="docs/mvn_trans.png" alt="Main tab / Video tab / New color palette tab" style="width:90%; height:auto;">

The left screenshot shows the **"Main" tab**. This tab is the anchor for the
other two tabs.

- The first third part provides input fields for complex parameters: **origin
  coordinates of the complex area** separated by the real part
  and complex part and **width and height of the complex area**. The last line
  shows the ratio (Width:Height) of the complex area.
- The next area shows **width and height of the drawing area (resolution)**.
  Additionally to the manual input you may select one of the predefined
  resolutions. Relevant for the next calculation are the values in the
  input/edit fields. Take care that the ratio of the complex area and the
  drawing area have the same value! To ease this conflict the ratio of the
  resolution is also shown. (Tip: defining areas to zoom in with the cursor
  takes into account the ratio by default.)
- Next you may select the **iteration limit** for the fractal formula. Good
  values are from 100 to 2500. The bigger the value, the time consuming the
  calculation will be (more detailled results). Additionally a list of **color
  palettes** provides a few predefined color palettes. This list may be
  extended by the user (see below).
- Next you see the **fractal indicator** which shows what kind of set
  (Mandelbrot or Julia) currently is active. Below you see three buttons:
  **"Reset"**, **"Stop"**, and **"Start"**: The "Reset" button resets all values
  to the values at the initial phase of the app. The "Stop" button stops any
  caclculation of the app, either of one set or the whole video creation
  process. The "Start" button starts a new calculation with the values above.
- Below you see the **window buttons and the progress bar**: The left button
  toggles the visibility of the "Fractal" window (see image below). With the
  **Quit** button you may end the whole application. The progress bar indicates
  how much of the fractal has been calculated or how much of the video rendering
  has been done (see "Videο" tab). The **status bar** below, shows progress in
  percentage, consumed process time to calculate the fractal set and other
  information.

The next screenshot, the second one, is the **"Video" tab**. To build a video
you have to provide the parameters of two Mandelbrot fractal sets: starting
point and ending point. You may provide the data manually or grab it from the
current Mandelbrot fractal set (preferred method). Depending which of the set is
smaller or bigger the video will zoom-in or zoom-out. Additionally you may
select the resolution (width and height), an existing color palette from a list,
frames per second, and duration (seconds) of the video.

Due to the time and ressource consuming video rendering, you may distribute the
calculation to more than one (virtual) processor (CPU kernel). The calculation
will be done in parallel! You may select from one to n-1 existing processors.
There exist the option to provide detailled statistics for each frame of the
rendering process: calculation time, used iteration limit, ... Additionally for
video rendering you may choose how the iteration limit may be adapted if it
differs from first and last frame: use logarithm for a smooth frame change or
disable it for a (significant) faster rendering.

At the end of the rendering process you select the directory the video will be
stored. During calculation and rendering the tab shows the progress. The
"Fractal" window shows the current frame of calculation/rendering. You may abort
the whole video creation via the "Stop" button on the "Main" tab or "Video" tab!

> [Attention]
> Please take care, that the fractal set ratio (width x height) is the same as
  the ratio of the resolution (width x height)!

The third screenshot shows the "**New color palette**" tab. With this window you
may define a new color palette. At the top of the window you can provide a name
for the new color palette. Pressing "Save" saves the new defined color palette
and adds it permanently to the internal color palette list.

For the theoretical background of this specific color palette calculation and
the meaning of these parameters you may follow these two links (the mastermind
of this is [Inigo Quilez](https://iquilezles.org/)):

- [Procedural Color Palette](https://iquilezles.org/articles/palettes/)
- [A simple formula to create beautiful color palettes](https://www.youtube.com/shorts/TH3OTy5fTog)

Additionally you are able to change the background color (default black). The
background color is the color of the origin fractal set!

## "Fractal" window

<!-- ![Fractal window](docs/fractal_window.jpg) --> <img src="docs/fractal_window.jpg" alt="Fractal window" style="width:95%; height:auto;">

The "Fractal" window, the biggest window of the app, shows the calculated
fractal set or the currently rendered video frame. Both in realtime! As soon as
you resize the window the image will be adapted.

## "History" window

<!-- ![History window](docs/history.jpg) --> <img src="docs/history.jpg" alt="History window" style="width:75%; height:auto;">

The "History" window shows all past calculations since starting the app the
first time on your computer. The entries are sorted by time. You can delete
single entries or delete the whole history. On the other side you may repeat a
specific calculation. The repeated one generates a new history entry!

## "Statistics" window

<!-- ![Statistics window](docs/statistics.jpg) --> <img src="docs/statistics.jpg" alt="Statistics window" style="width:75%; height:auto;">

In case you checked the option for "statistics" (see "Video" tab), the
**"Statistics" window** will be presented. In the chart with the bars you see
the calculation time of each frame by seconds. In the chart below you see the
used iteration limit for each frame. Pressing the LMB on a bar, the
corresponding frame will be shown as thumbnail. It shows details: fractal area,
iteration limit, and calculation time.

## Mouse and keyboard actions

### Julia set

You may switch from the Mandelbrot set to the Julia set by pressing [CTRL]+LMB
(Windows/Linux) or [Cmd(⌘)]+LMB (Apple) on any point of the calculated set.
Immediatly the calculation starts for the Julia set at this point. Of course
you may zoom-in in the Julia set, too. The fractal indicator (see above)
switches accordingly.

### Menu actions

- [CTRL]+[Q] (Windows/Linux) or [Cmd(⌘)]+[Q] (Apple): Quit the application
- [CTRL]+[S] (Windows/Linux) or [Cmd(⌘)]+[S] (Apple): Save the current image

- [CTRL]+[Shift]+[H] (Windows/Linux) or [Cmd(⌘)]+[Shift]+[H] (Apple):
  Show the "History" window
- [CTRL]+[Shift]+[M] (Windows/Linux) or [Cmd(⌘)]+[Shift]+[M] (Apple):
  Show "Main" tab
- [CTRL]+[Shift]+[N] (Windows/Linux) or [Cmd(⌘)]+[Shift]+[N] (Apple):
  Show "New color palette" tab
- [CTRL]+[Shift]+[V] (Windows/Linux) or [Cmd(⌘)]+[Shift]+[V] (Apple):
  Show "Video" tab

- [CTRL]+[Shift]+[T] (Windows/Linux) or [Cmd(⌘)]+[Shift]+[T] (Apple):
  Toggle between light mode theme and dark mode theme of the OS.

### Stop running calculation

To stop a (long) running calculation you may press the key [ESC], RMB or the
"Stop" button on the "Main" tab or the "video" tab.

### Zoom-in

By pressing the LMB only you may draw an rectangle with the cursor (based on the
current ratio, see item 3) which defines the area you want to zoom in. As soon
as the mouse button is released the calculation starts, the new values (see
items 1, 2, and 3 of the "Main") will be adapted accordingly.

## Development recommendations

The app is written in Python3 (**version 3.15** and newer) and PySide6 (6.2 and
newer).

### Resources

To iclude all necessary resources you need the Qt resource system (`.qrc`)
provided by PySide6 from Qt: "pyside6-rcc" (included already in the "pyside6"
package):

`pyside6-rcc resources.qrc -o resources_rc.py`

This file contains all "styles" as text and the images as binary code.

### Build

To build a standalone app you need "pyinstaller". You have to install it first:

`pip install pyinstaller`

In the next step you have to change in the directory where "main.py" is and
execute the following line in a terminal:

macOS:\
`pyinstaller --windowed --icon=ui/icon.icns --name=qtFractals main.py`

Windows 11:\
`pyinstaller --noconsole --onefile --icon=ui/Mandelbrot.ico main.py`

## Download & Installation

### macOS

* **[Direct download (.dmg)](https://github.com/OdysseusLSe/qtFractals/releases/latest/download/qtFractals.dmg)** *(Newest version)*
* You may find older versions at the [release site](https://github.com/OdysseusLSe/qtFractals/releases).

#### Installation

1. Download the DMG file and open it via double click.
2. Move the app to your **Applications** folder (`Applications`).

> [IMPORTANT]
> **Initial Launch Notice:** Because this application is not signed via the
  Mac App Store, macOS Gatekeeper may block its initial execution. On newer
  versions of macOS (Sequoia and later), right-clicking to bypass this
  warning is no longer supported.
>
> Should the application be blocked:
> 1. Dismiss the warning prompt.
> 2. Navigate to **System Settings > Privacy & Security**.
> 3. Scroll down to the **Security** section and select **Open Anyway**.
>
> Following this initial authorization, the application will launch normally
  via double-click.

## Notes of thanks

- `ui/reset.jpg`:
  [reset icons](https://www.flaticon.com/free-icons/reset),
  Reset icons created by Dixit Lakhani_02 - Flaticon
- `ui/start.jpg`:
  [music player icons](https://www.flaticon.com/free-icons/music-player),
  Music player icons created by judanna - Flaticon
- `ui/stop.jpg`:
  [delete icons](https://www.flaticon.com/free-icons/delete),
  Delete icons created by Pixel perfect - Flaticon
- All other icons:
  [p.yusukekamiyamane](https://p.yusukekamiyamane.com/),
  Fugue Icons created by
  [Yusuke Kamiyamane](https://p.yusukekamiyamane.com/about/)
