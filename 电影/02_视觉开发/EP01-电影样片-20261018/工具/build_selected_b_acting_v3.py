"""Native 2D acting candidate using the user's selected B voice and measured character timings."""
import hashlib
import json
import math
import sys
import wave
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "工具"))
import build_zhouyan_blender54 as B

CAST = ROOT / "配音" / "周砚-声线选角-v4"
CHECK = ROOT / "检查" / "周砚-B声线表演-v3"
CHECK.mkdir(parents=True, exist_ok=True)
OUT = ROOT / "动画工程" / "周砚-B声线对白表演候选-v3-Blender54.blend"
RIG = "RIG_周砚_分层动作_v1"
LEAD = .35
FPS = 24
FRAMES = 144
EXPECTED = "我打了六次电话退件也交回去了到底哪一步违规"
VISEMES = ["O", "A", "EI", "U", "EI", "EI", "A", "U", "EI", "EI", "A", "U", "U", "EI", "A", "EI", "A", "EI", "U", "EI", "U"]


def ease(a, b, frame):
    t = max(0., min(1., (frame - a) / (b - a)))
    return t * t * (3 - 2 * t)


def curve(keys, frame):
    if frame <= keys[0][0]:
        return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if a <= frame <= b:
            return va + (vb - va) * ease(a, b, frame)
    return keys[-1][1]


def prepare_audio_and_timing():
    manifest = json.loads((CAST / "声线设计记录.json").read_text(encoding="utf-8-sig"))
    assert manifest["selected_take"] == "B-温和松弛"
    take = next(row for row in manifest["takes"] if row["name"] == manifest["selected_take"])
    source = Path(take["review_file"])
    assert hashlib.sha256(source.read_bytes()).hexdigest() == take["review_sha256"]
    with wave.open(str(source), "rb") as wav:
        assert wav.getnchannels() == 1 and wav.getsampwidth() == 2
        sr = wav.getframerate()
        samples = wav.readframes(wav.getnframes())
    lead_n = round(LEAD * sr)
    tail_n = round(FRAMES / FPS * sr) - lead_n - len(samples) // 2
    assert tail_n > 0
    track = CHECK / "周砚-B声线-对白独立轨.wav"
    with wave.open(str(track), "wb") as wav:
        wav.setparams((1, 2, sr, 0, "NONE", "not compressed"))
        wav.writeframes(b"\0\0" * lead_n + samples + b"\0\0" * tail_n)
    asr = json.loads((CAST / "B-自动转写与逐字对齐.json").read_text(encoding="utf-8"))
    rows = asr[2]
    assert len(rows) == len(EXPECTED) == len(VISEMES)
    char_rows = []
    for i, (item, char, viseme) in enumerate(zip(rows, EXPECTED, VISEMES)):
        start, end = item["start_time"], item["end_time"]
        # The aligner assigned zero duration to the fast "一". Give it the final
        # 40 ms of "哪", bounded by the two measured neighbours, and record this edit.
        if i == 16:
            end = 3.96
        elif i == 17:
            start, end = 3.96, 4.0
        char_rows.append({"index": i, "text": char, "asr_text": item["text"],
                          "start": start + LEAD, "end": end + LEAD, "viseme": viseme})
    cues = []
    for a, b, text in [(0, 6, "我打了六次电话。"), (7, 13, "退件也交回去了。"), (14, 20, "到底哪一步违规？")]:
        cues.append({"start": char_rows[a]["start"], "end": char_rows[b]["end"], "text": text})
    data = {"track": str(track), "source_voice": str(source), "source_voice_sha256": take["review_sha256"],
            "duration": FRAMES / FPS, "lead_silence": LEAD, "tail_silence": tail_n / sr,
            "voice_pitch_and_pace_changed": False, "characters": char_rows, "cues": cues,
            "alignment_source": "Qwen3-ASR official demo with Qwen3-ForcedAligner-0.6B character timings",
            "alignment_review": ["ASR wrote 推荐 for scripted 退件; preserve the source script, possible homophone recognition ambiguity remains for listening review.",
                                 "Zero-duration 一 was bounded to 3.96–4.00 s in the original take.",
                                 "Character timings are not verified internal phoneme timings."],
            "approved_scope": "User selected B timbre; acting and sync are still review candidates."}
    (CHECK / "对白与逐字时间轴.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    def timestamp(t):
        ms = round(t * 1000)
        return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
    (CHECK / "对白字幕.srt").write_text("\n\n".join(f"{i+1}\n{timestamp(c['start'])} --> {timestamp(c['end'])}\n{c['text']}" for i, c in enumerate(cues)) + "\n", encoding="utf-8")
    return data


def articulation(frame, rows):
    t = (frame - 1) / FPS
    # Prepare a bilabial closure just before 步 and hold for two displayed frames.
    bu = rows[18]
    if bu["start"] - 2 / FPS <= t < bu["start"]:
        return "MBP", 0.
    for row in rows:
        if row["start"] - 1 / FPS <= t < row["end"] - .012:
            name = row["viseme"]
            base = {"A": .44, "EI": .17, "O": .31, "U": .16}[name]
            if row["index"] in (3, 16):
                base += .16
            return name, base
    return "REST", 0.


def render_sequence():
    seq = CHECK / "sequence"
    seq.mkdir(exist_ok=True)
    for frame in range(1, FRAMES + 1, 2):
        B.G.render_frame(str(seq / f"frame_{frame:04d}.png"), frame)
    print("RESULT " + json.dumps({"rendered_frames": 72, "path": str(seq)}, ensure_ascii=True))


def main():
    scene = bpy.context.scene
    assert bpy.app.version[:2] == (5, 4)
    timing = prepare_audio_and_timing()
    rig = bpy.data.objects[RIG]
    rig.animation_data_clear()
    for pb in rig.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = (0, 0, 0)
    head = bpy.data.objects["ART_head"]
    face = head.data.shape_keys
    hand = bpy.data.objects["ART_forearm_hand_L_v2"].data.shape_keys
    material_tree = head.data.materials[0].node_tree
    blink = material_tree.nodes["DRAWN_BLINK"]
    mouths = [bpy.data.objects["FACE_mouth_" + name] for name in ("REST", "A", "EI", "O", "U", "MBP")]
    for datablock in [face, hand, material_tree] + mouths + [m.data.shape_keys for m in mouths]:
        datablock.animation_data_clear()
    for key in face.key_blocks:
        key.value = 0
    scene.name = "SH020_B声线_对白表演候选_v3"
    scene.frame_start, scene.frame_end = 1, FRAMES
    scene.render.fps, scene.render.fps_base = FPS, 1
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 1280, 720, 100
    scene.timeline_markers.clear()
    wide = scene.camera
    wide.name = "CAM_SH020_中景_陈述证据"
    close = wide.copy()
    close.data = wide.data.copy()
    close.name = "CAM_SH030_中近景_要求解释"
    scene.collection.objects.link(close)
    close.location.x, close.location.z, close.data.ortho_scale = 1.1, .74, 5.2
    cut = 91
    scene.timeline_markers.new("SH020 中景：陈述证据", frame=1).camera = wide
    scene.timeline_markers.new("SH030 中近景：认真追问", frame=cut).camera = close
    beat_table = [(3, "目光先找对方"), (7, "头部跟随"), (19, "六次：小幅抬掌"),
                  (47, "停顿眨眼"), (69, "交回：说明证据"), (91, "切近景"),
                  (101, "哪一步：掌心摊开"), (119, "闭口等待"), (131, "眨眼收势")]
    for f, label in beat_table:
        scene.timeline_markers.new(label, frame=f)
    rotations = {
        "CTRL_chest": [(1, 0), (19, -.3), (33, -.45), (57, -.4), (75, -.65), (89, -.5), (99, -1.15), (117, -1.05), (139, -.7)],
        "CTRL_head": [(1, -.9), (5, -.9), (13, .4), (31, .6), (49, .1), (67, -.35), (85, -.1), (99, 1.35), (117, .9), (139, .25)],
        "CTRL_clavicle.L": [(1, 0), (15, .1), (23, .5), (41, .4), (65, .8), (81, .7), (93, .9), (101, 2.0), (119, 1.75), (139, 1.)],
        "CTRL_clavicle.R": [(1, 0), (19, -.1), (69, -.18), (99, -.35), (139, -.18)],
        "CTRL_upper_arm.L": [(1, 0), (19, .5), (41, .4), (69, .9), (87, .7), (99, 2.5), (119, 2.2), (139, 1.1)],
        "CTRL_forearm.L": [(1, 26), (13, 26), (23, 18), (37, 19), (57, 18), (71, 12), (83, 15), (91, 14), (101, -6), (109, -4), (119, -4), (139, 8)],
    }
    keyed = list(range(1, FRAMES + 1, 2)) + [FRAMES]
    mouth_rows = []
    for frame in keyed:
        for name, keys in rotations.items():
            pb = rig.pose.bones[name]
            pb.rotation_euler = (0, 0, math.radians(curve(keys, frame)))
            pb.keyframe_insert("rotation_euler", frame=frame, group=name)
        name, jaw = articulation(frame, timing["characters"])
        mouth_rows.append({"frame": frame, "viseme": name, "jaw": jaw})
        values = {"Eye_aim": ease(3, 5, frame),
                  "Brow_focus": curve([(1, .18), (17, .32), (37, .32), (55, .24), (69, .38), (85, .32), (99, .62), (119, .5), (139, .36)], frame),
                  "Jaw_open": jaw, "Jaw_set": .22 * ease(117, 131, frame),
                  "Blink_test": .43 if frame in (45, 49, 129, 133) else 0}
        for key, value in values.items():
            face.key_blocks[key].value = value
            face.key_blocks[key].keyframe_insert("value", frame=frame, group="Face")
        blink.outputs[0].default_value = int(frame in (47, 131))
        blink.outputs[0].keyframe_insert("default_value", frame=frame)
        for mouth in mouths:
            mouth.hide_render = mouth.hide_viewport = mouth["viseme"] != name
            mouth.keyframe_insert("hide_render", frame=frame)
            mouth.keyframe_insert("hide_viewport", frame=frame)
            follow = mouth.data.shape_keys.key_blocks["Jaw_follow"]
            follow.value = jaw
            follow.keyframe_insert("value", frame=frame)
        for key, keys in {"Thumb_release": [(1, .1), (21, .25), (69, .4), (101, .7), (119, .62), (139, .32)],
                          "Fingers_relax": [(1, .15), (23, .25), (71, .35), (103, .58), (119, .54), (139, .26)]}.items():
            hand.key_blocks[key].value = curve(keys, frame)
            hand.key_blocks[key].keyframe_insert("value", frame=frame)
    for datablock in [rig, face, hand, material_tree] + mouths + [m.data.shape_keys for m in mouths]:
        B.A.set_interpolation(datablock, "CONSTANT")
    se = scene.sequence_editor_create()
    sound = se.strips.new_sound("周砚_B_用户选定声线", timing["track"], channel=1, frame_start=1)
    sound.show_waveform = True
    scene.use_audio_scrub, scene.sync_mode = True, "AUDIO_SYNC"
    bpy.ops.file.pack_all()
    contact_errors = []
    visibility_errors = []
    silent_open_errors = []
    for frame in range(1, FRAMES + 1):
        scene.frame_set(frame)
        contact_errors.append((rig.pose.bones["CTRL_forearm.R"].tail - rig.pose.bones["CTRL_wrist_contact.R"].head).length)
        visible = [m["viseme"] for m in mouths if not m.hide_render]
        if len(visible) != 1:
            visibility_errors.append(frame)
        t = (frame - 1) / FPS
        if all(not (cue["start"] - 2 / FPS <= t < cue["end"] + 2 / FPS) for cue in timing["cues"]):
            if visible != ["REST"]:
                silent_open_errors.append(frame)
    assert not visibility_errors and not silent_open_errors
    assert max(contact_errors) < .0001
    report = {"file": str(OUT), "blender": bpy.app.version_string, "frames": FRAMES, "fps": FPS,
              "voice": "B-温和松弛, user selected timbre", "voice_pitch_and_pace_changed": False,
              "source_audio_in_blend_packed": bool(sound.sound.packed_file),
              "packed_images": sum(bool(i.packed_file) for i in bpy.data.images),
              "right_wrist_contact_max_error": max(contact_errors), "mouth_visibility_errors": visibility_errors,
              "silent_open_errors": silent_open_errors, "camera_cut_frame": cut,
              "camera_scope": "Two orthographic shot sizes from the same side of the dialogue axis; no 3D turn or physical dolly claim.",
              "phoneme_sync_verified": False, "character_timing_measured": True,
              "limitations": ["Character alignment has a homophone transcription ambiguity and one bounded manual timing repair.",
                              "Six drawn visemes with native jaw/lid/gaze/body/hand keys; connected-speech transitions remain draft.",
                              "Finger group controls are not individual finger rigging; smartphone is still a provisional prop.",
                              "This six-second acting candidate is not an animation-film-quality approval or a completed episode."]}
    (CHECK / "表演与绑定校验.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (CHECK / "口型与表演关键帧.json").write_text(json.dumps({"beats": beat_table, "mouth": mouth_rows, "body_rotation_degrees": rotations}, ensure_ascii=False, indent=2), encoding="utf-8")
    notes = bpy.data.texts.new("READ_ME_v3_B声线对白候选")
    notes.write("用户已选 B 温和男声，只锁定声线。\n本工程使用该条原始节奏，独立声音轨已打包。中景陈述、近景追问，6秒，24fps，动作按两帧一张。\n逐字时间轴用于嘴型草稿，不是最终音素同步或成片验收。退件的自动识别存在同音字歧义，一字的零时长已记录为有界修复。\n")
    scene.frame_set(1)
    scene.camera = wide
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
    for frame in (1, 11, 21, 47, 73, 89, 93, 103, 115, 135):
        B.G.render_frame(str(CHECK / f"review-{frame:03d}.png"), frame)
    print("RESULT " + json.dumps(report, ensure_ascii=True))


if __name__ == "__main__":
    if "--sequence-only" in sys.argv:
        render_sequence()
    else:
        main()
