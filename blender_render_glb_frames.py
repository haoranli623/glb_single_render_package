import argparse
import os
import sys

import bpy
from mathutils import Vector


def parse_args():
    argv = sys.argv
    argv = argv[argv.index("--") + 1 :] if "--" in argv else []
    parser = argparse.ArgumentParser(description="Blender helper: render one GLB to PNG frames.")
    parser.add_argument("--glb-path", "--glb_path", required=True)
    parser.add_argument("--frames-dir", "--frames_dir", required=True)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--res-x", "--res_x", type=int, default=960)
    parser.add_argument("--res-y", "--res_y", type=int, default=540)
    parser.add_argument("--max-frames", "--max_frames", type=int, default=16)
    return parser.parse_args(argv)


def reset_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    for datablock in (
        bpy.data.meshes,
        bpy.data.lights,
        bpy.data.cameras,
        bpy.data.armatures,
        bpy.data.materials,
    ):
        for item in list(datablock):
            if item.users == 0:
                datablock.remove(item)


def get_bbox_world(mesh_objects):
    corners = []
    for obj in mesh_objects:
        corners.extend([obj.matrix_world @ Vector(c) for c in obj.bound_box])
    min_v = Vector((min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners)))
    max_v = Vector((max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners)))
    center = (min_v + max_v) * 0.5
    size = max_v - min_v
    return center, max(size.x, size.y, size.z)


def point_toward(obj, target_loc):
    direction = target_loc - obj.location
    if direction.length > 1e-8:
        obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def add_lights(center, max_dim):
    def add_area(name, loc, energy):
        light_data = bpy.data.lights.new(name=name, type="AREA")
        light_data.energy = energy
        light_data.size = max(1.0, max_dim * 0.8)
        light_obj = bpy.data.objects.new(name=name, object_data=light_data)
        bpy.context.collection.objects.link(light_obj)
        light_obj.location = loc
        point_toward(light_obj, center)

    add_area("Key", center + Vector((max_dim * 2.0, -max_dim * 2.0, max_dim * 2.5)), 1800)
    add_area("Fill", center + Vector((-max_dim * 2.0, -max_dim * 1.5, max_dim * 1.2)), 900)
    add_area("Rim", center + Vector((0.0, max_dim * 2.8, max_dim * 2.2)), 1200)


def main():
    args = parse_args()
    if not os.path.isfile(args.glb_path):
        raise FileNotFoundError(args.glb_path)
    os.makedirs(args.frames_dir, exist_ok=True)

    reset_scene()
    bpy.ops.import_scene.gltf(filepath=args.glb_path)
    mesh_objects = [o for o in bpy.data.objects if o.type == "MESH"]
    if not mesh_objects:
        raise RuntimeError(f"No MESH objects imported from {args.glb_path}")

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.fps = args.fps
    scene.render.resolution_x = args.res_x
    scene.render.resolution_y = args.res_y
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = os.path.join(args.frames_dir, "frame_")

    frame_start = int(scene.frame_start)
    frame_end = int(scene.frame_end)
    if args.max_frames and args.max_frames > 0:
        frame_end = min(frame_end, frame_start + args.max_frames - 1)
    scene.frame_start = frame_start
    scene.frame_end = frame_end

    center, max_dim = get_bbox_world(mesh_objects)
    target = bpy.data.objects.new("Target", None)
    bpy.context.collection.objects.link(target)
    target.location = center

    cam_data = bpy.data.cameras.new("Camera")
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    dist = max(2.5, max_dim * 2.5)
    cam_obj.location = center + Vector((0.0, -dist, dist * 0.45))
    con = cam_obj.constraints.new(type="TRACK_TO")
    con.target = target
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"

    add_lights(center, max_dim)

    print(f"[info] glb: {args.glb_path}")
    print(f"[info] frame dir: {args.frames_dir}")
    print(f"[info] frame range: {scene.frame_start}..{scene.frame_end}")
    bpy.ops.render.render(animation=True)
    print("[done] frame render complete")


if __name__ == "__main__":
    main()
