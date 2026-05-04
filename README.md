# Single GLB to MP4 Renderer

A minimal renderer for one GLB file at a time.

Requirements:
- Python 3
- Blender
- ffmpeg

Example:

```bash
python render_one_glb_to_mp4.py \
  --glb-path /path/to/input.glb \
  --out-mp4 /path/to/output.mp4 \
  --blender-bin /path/to/blender \
  --ffmpeg-bin ffmpeg \
  --work-dir /tmp/glb_render_work/input \
  --fps 24 \
  --res-x 960 \
  --res-y 540 \
  --max-frames 16 \
  --ffmpeg-threads 4
```

`--work-dir` is a temporary folder for rendered PNG frames. It is removed after success unless `--keep-frames` is set.

`blender_render_glb_frames.py` is an internal helper. Do not run it directly with normal Python; the main script calls it through Blender.
