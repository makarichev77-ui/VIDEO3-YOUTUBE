"""Modular, flat-shaded characters and the bench guitar."""

from math import pi, radians, sin

from mathutils import Vector

from ep01_geometry import material


def segment(stage, start, end, width, mat, parent, name):
    stage.tube(start, end, width, mat, end_radius=width * 0.83,
               sides=6, parent=parent, name=name)


def arm(stage, root, label, shoulder, elbow, wrist, jacket, skin, stripe):
    joint = stage.pivot(label, shoulder, root)
    elbow = Vector(elbow) - Vector(shoulder)
    wrist = Vector(wrist) - Vector(shoulder)
    for start, end in (((0, 0, 0), elbow), (elbow, wrist)):
        segment(stage, start, end, 0.084, jacket, joint, label + " sleeve")
        if stripe:
            for dx in (-0.025, 0.022):
                offset = Vector((dx, -0.069, 0))
                stage.tube(Vector(start) + offset, end + offset, 0.009, stripe,
                           sides=5, parent=joint, name="Tracksuit sleeve stripe")
    stage.oval(wrist, (0.07, 0.049, 0.052), skin, parent=joint, name=label + " hand")
    return joint


def character(stage, name, at, yaw, colors, *, seated=False, arms=None, tracksuit=False):
    skin, cheek, hair, jacket, seam, trousers = [
        material(name + " / " + label, color)
        for label, color in zip(("skin", "cheek", "hair", "jacket", "seam", "trousers"), colors)
    ]
    eye = material(name + " / eye", "2a211f")
    white = material(name + " / off white", "dcd0a8")
    sole = material(name + " / outsole", "22262b")
    root = stage.pivot(name, at)
    root.rotation_euler.z = yaw

    hip = 0.64 if seated else 0.94
    shoulder = hip + 0.49
    stage.loft(name + " jacket", [(0, 0, hip, 0.23, 0.145),
                                 (0, 0, hip + 0.19, 0.22, 0.151),
                                 (0, 0.01, shoulder, 0.29, 0.155),
                                 (0, 0.02, shoulder + 0.06, 0.15, 0.13)],
               jacket, sides=8, parent=root)
    stage.box((0, -0.145, hip + 0.245), (0.014, 0.016, 0.48), seam, parent=root)
    stage.box((-0.125, -0.132, shoulder - 0.12), (0.092, 0.012, 0.035),
              white if tracksuit else seam, parent=root, name="Chest patch")
    stage.tube((0, 0, shoulder - 0.01), (0, 0, shoulder + 0.10),
               0.113, seam, parent=root, name="Collar")

    for sign in (-1, 1):
        x = sign * 0.14
        knee = (x * 1.17, -0.40, 0.51) if seated else (x * 1.1, -0.043, 0.46)
        foot = (x * 1.23, -0.35 if seated else 0.02, 0.09)
        segment(stage, (x, 0, hip + 0.025), knee, 0.132, trousers, root, "Trouser thigh")
        segment(stage, knee, foot, 0.105, trousers, root, "Trouser calf")
        x, y, _ = foot
        stage.box((x, y - 0.092, 0.032), (0.205, 0.34, 0.05), sole, parent=root)
        stage.oval((x, y - 0.087, 0.083), (0.104, 0.175, 0.063), white,
                   parent=root, name="Sneaker")
        for lace in range(3):
            stage.box((x, y - 0.13 + lace * 0.034, 0.135),
                      (0.095, 0.011, 0.012), sole, parent=root, name="Lace")

    head = stage.pivot(name + " head", (0, -0.016, shoulder + 0.24), root)
    stage.tube((0, 0.022, -0.18), (0, 0.022, -0.07), 0.075, skin, parent=head)
    stage.loft(name + " face", [(0, -0.005, -0.147, 0.095, 0.081),
                                (0, -0.006, -0.094, 0.144, 0.117),
                                (0, 0, 0.045, 0.155, 0.123),
                                (0, 0.015, 0.126, 0.135, 0.123)],
               skin, sides=10, parent=head)
    stage.loft(name + " haircut", [(0, 0.022, 0.051, 0.156, 0.123),
                                    (0, 0.011, 0.141, 0.146, 0.131),
                                    (0, 0.018, 0.175, 0.092, 0.094)],
               hair, sides=10, parent=head)
    stage.box((-0.064, -0.105, 0.094), (0.12, 0.029, 0.058), hair,
              parent=head, yaw=-0.12, name="Fringe")
    for sign in (-1, 1):
        stage.oval((sign * 0.152, -0.003, -0.016), (0.027, 0.042, 0.06),
                   cheek, parent=head, name="Ear")
        stage.box((sign * 0.063, -0.122, 0.011), (0.044, 0.014, 0.021),
                  eye, parent=head, name="Eye")
        stage.box((sign * 0.059, -0.13, 0.014), (0.011, 0.005, 0.008),
                  white, parent=head, name="Catchlight")
        stage.box((sign * 0.066, -0.122, 0.045), (0.058, 0.016, 0.014),
                  hair, parent=head, name="Brow")
    stage.oval((0, -0.124, -0.033), (0.033, 0.036, 0.041), cheek, parent=head, name="Nose")
    stage.box((0, -0.113, -0.079), (0.068, 0.014, 0.012), cheek,
              parent=head, name="Mouth")

    joints = []
    for side, (elbow, wrist) in zip((-1, 1), arms):
        joints.append(arm(stage, root, name + (" right" if side == -1 else " left"),
                          (side * 0.25, 0, shoulder - 0.045), elbow, wrist,
                          jacket, skin, white if tracksuit else None))
    return root, head, joints


def nod(head, poses):
    for frame, angle, turn in poses:
        head.rotation_euler = (radians(angle), 0, radians(turn))
        head.keyframe_insert(data_path="rotation_euler", frame=frame)


def guitar(stage, root):
    caramel = material("Guitar / varnished cedar", "bb723c", weather=31)
    rim = material("Guitar / binding", "f0c184")
    dark = material("Guitar / walnut", "422620")
    black = material("Guitar / sound hole", "181419")
    brass = material("Guitar / steel and brass", "e2ccb1", metal=0.35)
    profile = [(-0.23, -0.07), (-0.21, -0.22), (-0.12, -0.29), (0.02, -0.30),
               (0.15, -0.22), (0.16, -0.13), (0.11, -0.035), (0.13, 0.05),
               (0.17, 0.12), (0.13, 0.20), (0.04, 0.23), (-0.07, 0.20),
               (-0.15, 0.15), (-0.15, 0.07), (-0.20, 0.015)]
    instrument = stage.pivot("Acoustic guitar", (-0.09, -0.302, 0.88), root)
    instrument.rotation_euler.y = radians(60)
    count = len(profile)
    walls = [(i, (i + 1) % count, (i + 1) % count + count, i + count)
             for i in range(count)]
    for name, back, front, scale, mat in (("Body", 0.039, -0.053, 1, dark),
                                         ("Binding", -0.051, -0.058, 1.008, rim),
                                         ("Soundboard", -0.057, -0.063, 0.965, caramel)):
        verts = [(x * scale, y, z * scale) for y in (back, front) for x, z in profile]
        faces = [tuple(reversed(range(count))), tuple(range(count, count * 2)), *walls]
        stage.mesh(name, verts, faces, mat, instrument)
    stage.tube((0, -0.064, 0.044), (0, -0.07, 0.044), 0.079, rim,
               sides=16, parent=instrument, name="Inlaid rosette")
    stage.tube((0, -0.071, 0.044), (0, -0.075, 0.044), 0.064, black,
               sides=14, parent=instrument, name="Sound hole")
    stage.box((0, -0.074, -0.162), (0.21, 0.027, 0.046), dark, parent=instrument)
    stage.box((0, -0.045, 0.378), (0.083, 0.047, 0.41), dark, parent=instrument)
    stage.box((0, -0.06, 0.624), (0.129, 0.039, 0.13), caramel, parent=instrument)
    for index in range(8):
        stage.box((0, -0.073, 0.16 + 0.055 * index), (0.084, 0.009, 0.006),
                  brass, parent=instrument, name="Fret")
    for index in range(6):
        x = (index - 2.5) * 0.011
        stage.tube((x * 2, -0.091, -0.157), (x, -0.083, 0.662), 0.002,
                   brass, sides=4, parent=instrument, name="String")
        sign = (-1) ** index
        stage.box((sign * 0.078, -0.06, 0.581 + 0.033 * (index // 2)),
                  (0.037, 0.043, 0.02), brass, parent=instrument, name="Tuning key")


def vovan(stage, at):
    root, head, (strumming, fingering) = character(
        stage, "Молодой Вован", at, -0.09,
        ("de9d77", "ac634d", "362922", "1d6266", "c4d8be", "273644"),
        seated=True, tracksuit=True,
        arms=(((-0.32, -0.20, 0.91), (-0.06, -0.39, 0.90)),
              ((0.38, -0.20, 0.89), (0.35, -0.35, 1.14))))
    guitar(stage, root)
    nod(head, ((1051, 13, 16), (1117, 4, 7), (1200, 15, 19), (1290, 6, 3),
               (1385, 16, 14), (1500, 11, 12)))
    for frame in range(1051, 1502, 5):
        strumming.rotation_euler.y = 0.16 * sin((frame - 1051) * pi / 10)
        strumming.keyframe_insert(data_path="rotation_euler", frame=frame)
    for frame in range(1051, 1502, 24):
        fingering.rotation_euler.z = 0.08 * sin((frame - 1051) * pi / 48)
        fingering.keyframe_insert(data_path="rotation_euler", frame=frame)
