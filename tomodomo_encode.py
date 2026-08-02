#!/usr/bin/env python3
"""Encode video to one of the TOMODOMO-compatible profiles discovered from stock files.
Requires ffmpeg and ffprobe in PATH.
"""
from __future__ import annotations
import argparse, json, shutil, subprocess, sys
from pathlib import Path

PROFILES = {
    "video30": {"fps": 30, "q": 4, "silent": False},
    "av24":    {"fps": 24, "q": 4, "silent": False},
    "idle24":  {"fps": 24, "q": 1, "silent": True},
}

def has_audio(path: Path) -> bool:
    p = subprocess.run([
        "ffprobe", "-v", "error", "-select_streams", "a:0",
        "-show_entries", "stream=index", "-of", "json", str(path)
    ], capture_output=True, text=True, check=True)
    return bool(json.loads(p.stdout).get("streams"))

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("input", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--profile", choices=PROFILES, default="video30")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()

    for exe in ("ffmpeg", "ffprobe"):
        if not shutil.which(exe):
            print(f"ERROR: {exe} not found in PATH", file=sys.stderr)
            return 2
    if not args.input.is_file():
        print(f"ERROR: input not found: {args.input}", file=sys.stderr)
        return 2
    if args.output.exists() and not args.overwrite:
        print(f"ERROR: output exists; add --overwrite: {args.output}", file=sys.stderr)
        return 2

    p = PROFILES[args.profile]
    vf = (
        f"fps={p['fps']},"
        "scale=480:480:force_original_aspect_ratio=decrease:flags=lanczos:out_range=full,"
        "pad=480:480:(ow-iw)/2:(oh-ih)/2:black,format=yuvj420p"
    )
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "warning"]
    cmd += ["-y" if args.overwrite else "-n", "-i", str(args.input)]

    use_silence = p["silent"] or not has_audio(args.input)
    if use_silence:
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono"]
        cmd += ["-map", "0:v:0", "-map", "1:a:0", "-shortest"]
    else:
        cmd += ["-map", "0:v:0", "-map", "0:a:0"]

    cmd += [
        "-vf", vf,
        "-fps_mode", "cfr",
        "-c:v", "mjpeg", "-q:v", str(p["q"]),
        "-pix_fmt", "yuvj420p", "-color_range", "pc", "-colorspace", "bt470bg",
        "-c:a", "pcm_s16le", "-ar", "48000", "-ac", "1",
        "-map_metadata", "-1", "-f", "avi", str(args.output),
    ]
    print("Running:", " ".join(map(str, cmd)))
    return subprocess.run(cmd).returncode

if __name__ == "__main__":
    raise SystemExit(main())
