#!/usr/bin/env python3
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render one GLB file to one MP4.")
    parser.add_argument("--glb-path", type=Path, required=True, help="Input .glb file.")
    parser.add_argument("--out-mp4", type=Path, required=True, help="Output .mp4 path.")
    parser.add_argument("--blender-bin", type=Path, required=True, help="Path to Blender executable.")
    parser.add_argument("--ffmpeg-bin", default="ffmpeg", help="Path to ffmpeg executable, or 'ffmpeg' on PATH.")
    parser.add_argument("--work-dir", type=Path, required=True, help="Temporary frame directory root.")
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--res-x", type=int, default=960)
    parser.add_argument("--res-y", type=int, default=540)
    parser.add_argument("--max-frames", type=int, default=16, help="Use 0 to render the full imported animation range.")
    parser.add_argument("--ffmpeg-threads", type=int, default=0, help="Optional ffmpeg thread limit. 0 means ffmpeg default.")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--keep-frames", action="store_true")
    return parser.parse_args()


def run(cmd: list[str]) -> None:
    print("$ " + " ".join(cmd), flush=True)
    proc = subprocess.run(cmd)
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed with exit code {proc.returncode}")


def main() -> None:
    args = parse_args()
    if not args.glb_path.exists():
        raise FileNotFoundError(args.glb_path)
    if not args.blender_bin.exists():
        raise FileNotFoundError(args.blender_bin)
    if args.out_mp4.exists() and not args.overwrite:
        raise FileExistsError(f"Output exists; pass --overwrite to replace it: {args.out_mp4}")

    script_dir = Path(__file__).resolve().parent
    blender_script = script_dir / "blender_render_glb_frames.py"
    if not blender_script.exists():
        raise FileNotFoundError(blender_script)

    frames_dir = args.work_dir / "frames"
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    frames_dir.mkdir(parents=True, exist_ok=True)
    args.out_mp4.parent.mkdir(parents=True, exist_ok=True)

    run(
        [
            str(args.blender_bin),
            "-b",
            "-P",
            str(blender_script),
            "--",
            "--glb-path",
            str(args.glb_path),
            "--frames-dir",
            str(frames_dir),
            "--fps",
            str(args.fps),
            "--res-x",
            str(args.res_x),
            "--res-y",
            str(args.res_y),
            "--max-frames",
            str(args.max_frames),
        ]
    )

    ffmpeg_cmd = [
        args.ffmpeg_bin,
        "-y",
        "-framerate",
        str(args.fps),
        "-start_number",
        "1",
        "-i",
        str(frames_dir / "frame_%04d.png"),
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
    ]
    if args.ffmpeg_threads > 0:
        ffmpeg_cmd.extend(["-threads", str(args.ffmpeg_threads)])
    ffmpeg_cmd.append(str(args.out_mp4))
    run(ffmpeg_cmd)

    if not args.out_mp4.exists() or args.out_mp4.stat().st_size <= 0:
        raise RuntimeError(f"Missing or empty output MP4: {args.out_mp4}")

    if not args.keep_frames:
        shutil.rmtree(args.work_dir, ignore_errors=True)

    print(f"[done] saved: {args.out_mp4}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"[error] {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(1)
