"""Verify the evaluated jaw and lip shapes against the edit's speaker and audio keys."""
import json
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "out/ep04_work"
plan = json.loads((ROOT / "handoff/ep04_edit.json").read_text("utf8"))
keys = json.loads((WORK / "mouth.json").read_text("utf8"))
scene = bpy.context.scene
fps = plan["fps"]
faces = {"sanka":"Санька", "dimon":"Димон", "vovan":"Молодой Вован"}
mouths = {role:bpy.data.objects[name+" face"].data.shape_keys for role,name in faces.items()}
windows = [(round(start*fps),round(end*fps)+1,role) for start,end,role,_ in plan["dialogue"]]
active = dict.fromkeys(faces,0)
frame_total = plan["seconds"]*fps
assert scene.frame_end == frame_total

for frame in range(1,frame_total+1):
    scene.frame_set(frame)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    tutor=bpy.data.objects["Учительница face"].data.shape_keys.evaluated_get(depsgraph)
    assert all(abs(p.value)<1e-5 for p in list(tutor.key_blocks)[1:3]),frame
    on_screen_audio = []
    for role, mouth in mouths.items():
        evaluated = mouth.evaluated_get(depsgraph)
        jaw, rounding = [key.value for key in list(evaluated.key_blocks)[1:3]]
        _, expected_jaw, expected_round = keys[role][frame-1]
        assert abs(jaw-expected_jaw)<1e-4 and abs(rounding-expected_round)<1e-4, (frame,role,jaw,expected_jaw)
        if jaw>.03:
            assert any(a<=frame<=b and who==role for a,b,who in windows), (frame,role)
            active[role]+=1
            on_screen_audio.append(role)
    assert len(on_screen_audio)<=1, (frame,on_screen_audio)

assert all(count>0 for count in active.values()), active
report = {"frames_checked":frame_total, "mouth_frames_by_speaker":active,
          "unexpected_mouth_movements":0, "overlapping_speakers":0, "silent_teacher_frames":frame_total}
(WORK / "lips_check.json").write_text(json.dumps(report,indent=2)+"\n","utf8")
