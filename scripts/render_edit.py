"""Export the open Blender file's programme edit, including its title and sound strips.

blender -b scene.blend --python-exit-code 1 -P scripts/render_edit.py -- --output edit.mp4
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import bpy


def export(options):
    edit, = [scene for scene in bpy.data.scenes if scene.get("Film role") == "Camera edit"]
    first = edit.frame_start if options.first is None else options.first
    last = edit.frame_end if options.last is None else options.last
    if not edit.frame_start <= first <= last <= edit.frame_end:
        raise ValueError(f"Choose programme frames within {edit.frame_start}–{edit.frame_end}.")
    output = options.output.resolve()
    if output.suffix.lower() != ".mp4":
        raise ValueError("Use an .mp4 output filename.")

    bpy.context.window.scene = edit
    render = edit.render
    render.use_sequencer = True
    render.use_file_extension = False
    render.image_settings.media_type = "VIDEO"
    render.image_settings.file_format = "FFMPEG"
    render.ffmpeg.format = "MPEG4"
    render.ffmpeg.codec = "H264"
    render.ffmpeg.constant_rate_factor = "HIGH"
    render.ffmpeg.audio_codec = "AAC"
    render.ffmpeg.audio_mixrate = 48000
    render.ffmpeg.audio_bitrate = 320
    render.ffmpeg.audio_channels = "STEREO"
    if options.preview:
        render.resolution_percentage = 25
        cameras = {strip.scene for strip in edit.sequence_editor.strips if strip.type == "SCENE"}
        for scene in cameras:
            scene.cycles.samples = min(scene.cycles.samples, 4)
            scene.cycles.adaptive_min_samples = 1
    edit.frame_start, edit.frame_end = first, last
    edit.frame_set(first)

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as scratch:
        movie = Path(scratch) / "programme.mp4"
        render.filepath = str(movie)
        bpy.ops.render.render(animation=True, scene=edit.name)
        args = ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(movie)]
        streams = json.loads(subprocess.check_output(args))["streams"]
        video, = [s for s in streams if s["codec_type"] == "video"]
        audio, = [s for s in streams if s["codec_type"] == "audio"]
        if int(video["nb_frames"]) != last - first + 1 or video["codec_name"] != "h264":
            raise ValueError("The exported movie does not contain the requested video frames.")
        if (audio["codec_name"], audio["sample_rate"], audio["channels"]) != ("aac", "48000", 2):
            raise ValueError("The exported movie is missing its 48 kHz stereo soundtrack.")
        movie.replace(output)
    print(f"{output} · programme frames {first}–{last} · {video['width']}×{video['height']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--first", type=int, help="First programme frame, inclusive")
    parser.add_argument("--last", type=int, help="Last programme frame, inclusive")
    parser.add_argument("--preview", action="store_true", help="Use quarter-size frames and up to four Cycles samples")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    export(parser.parse_args(argv))
