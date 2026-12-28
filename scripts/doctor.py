#!/usr/bin/env python3
"""Check the local ffmpeg tools and required build features."""

import json
import shutil
import subprocess


def run_version(path):
    try:
        result = subprocess.run(
            [path, "-version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,encoding="utf-8",errors="replace",
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0 and bool(result.stdout.strip())


def supports(path, option, feature):
    try:
        result = subprocess.run(
            [path, option],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,encoding="utf-8",errors="replace",
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0 and any(
        len(parts) >= 2 and parts[1] == feature
        for parts in map(str.split, result.stdout.splitlines())
    )


def main():
    missing = []
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")

    for name, path in (("ffmpeg", ffmpeg), ("ffprobe", ffprobe)):
        if path is None or not run_version(path):
            missing.append(name)

    for option,feature in [("-filters","subtitles"),("-encoders","libx264"),
                           ("-encoders","aac"),("-encoders","prores_ks")]:
        if not ffmpeg or not supports(ffmpeg,option,feature):
            missing.append("ffmpeg "+feature)

    result = {"ok": not missing, "missing": missing}
    print(json.dumps(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
