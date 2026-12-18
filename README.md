# VidVersus

Visual comparison of videos, side by side or in split screen. Decoding is done by FFmpeg (through PyAV), so DNxHR, ProRes, H.264 and many other formats work.

![VidVersus screenshot](assets/vidversus.png)

## Features

- Side-by-side view and A/B split screen with a movable wipe
- Synchronized playback, zoom and pan
- Frame stepping, playback speed from 0.1x to 2x
- In/Out points and a Loop button
- Timeline in frame numbers or in time
- Reference video (**REF**) that sets the display size of the others
- Reorder videos from the name lists or by dragging a name; remove with ✕
- History of the last 5 comparisons, restored with their In/Out points, position and settings
- The window size and position are remembered

## Download

Get the latest files from the [Releases](https://github.com/herlegon/VidVersus/releases) page.

### Windows 11

| File | What it is |
|---|---|
| `VidVersus-<version>-setup.exe` | Installer: Start menu entry, optional desktop shortcut, uninstaller |
| `VidVersus-<version>-portable.exe` | Single file, no installation. It starts a little slower. |

The files are not signed, so Windows SmartScreen may warn you the first time: click **More info**, then **Run anyway**.

### Ubuntu and Debian

Download `VidVersus-<version>-x86_64.AppImage`, then:

```bash
chmod +x VidVersus-*-x86_64.AppImage
./VidVersus-*-x86_64.AppImage a.mxf b.mxf
```

It is built on Ubuntu 22.04, so it runs on Ubuntu 22.04 and later, and on Debian 12 and later. If it complains about FUSE, run it with `--appimage-extract-and-run`.

## Run from the sources

Requires Python 3.14 on Windows or Linux. With [Miniconda](https://docs.conda.io/en/latest/miniconda.html), run these from the project folder (Linux terminal, or Anaconda Prompt on Windows):

```bash
conda create -n m python=3.14
conda activate m
pip install -r requirements.txt
```

On Ubuntu and Debian, Qt also needs the `libxcb-cursor0` package.

Run `conda activate m` again in each new terminal, then:

```bash
python VidVersus.py                      # then use "Add media" or drag and drop
python VidVersus.py a.mxf b.mxf c.mxf    # column order = argument order
python VidVersus.py "renders/*.mov"      # wildcards
python VidVersus.py --help
```

The packaged versions take the same arguments (the Windows ones print nothing for `--help`, as they have no console).

## Controls

| Action | Control |
|---|---|
| Add videos | **Add media**, drag and drop, `Ctrl+O` |
| Start a new comparison | **New**, `Ctrl+N` |
| Reopen a recent comparison | History menu, next to **Add media** |
| Play / pause | `Space` |
| Previous / next frame | `←` / `→` |
| Loop between In and Out | **Loop** button |
| Set In / Out point | `I` / `O`, or drag the triangles under the timeline |
| Timeline in frames or in time | The two buttons right of the timeline |
| Zoom | Mouse wheel, zoom menu, or the 100 % and Fit buttons |
| Fit to window | `F` |
| Pan | Drag the image |
| Full screen | `F11` |
| Choose which video a column shows | Click its name |
| Move a column | Drag its name |
| Set or clear the reference | **REF** |

In split screen, the first two videos are compared (A on the left, B on the right).

## Limitations

- The display is 8-bit RGB, even for 10-bit or 12-bit sources.
- No audio.
- Decoding runs on the CPU: frames are skipped during playback if it cannot keep up.
- Resizing to the reference uses its exact width and height (a different aspect ratio is stretched). It affects the display only (bilinear filtering).
- Untagged files are read as Rec.709 from 720 lines up, Rec.601 below.