#!/usr/bin/env python3
"""Astral Age Sprint entrypoint (program/v1).

Copies this repository's keyframes.jpg — the 8-still sheet of video.mp4,
made with the kit's exact ffmpeg commands — to the output directory as
entry.png and prints its path. Standard library only.
"""

import os
import shutil
import sys


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source = os.path.join(here, "keyframes.jpg")
    if not os.path.isfile(source):
        print(f"missing keyframes sheet: {source}", file=sys.stderr)
        raise SystemExit(1)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "entry.png")
    shutil.copyfile(source, out)
    print(out)


if __name__ == "__main__":
    main()
