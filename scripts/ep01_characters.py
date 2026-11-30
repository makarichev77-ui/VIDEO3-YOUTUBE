"""Modular, flat-shaded characters and the bench guitar."""

from math import pi, radians, sin

from mathutils import Vector

from ep01_geometry import material, textured_material
from ep01_faces import face
from ep01_guitar_hands import animate_player, fretting_hand, picking_hand


def segment(stage, start, end, width, mat, parent, name):
    stage.tube(start, end, width, mat, end_radius=width * 0.83,
               sides=6, parent=parent, name=name)


def arm(stage, root, label, shoulder, elbow, wrist, jacket, skin, stripe):
    # Two rigid links. The pole selects the elbow side of the shoulder/wrist triangle.
    shoulder = Vector(shoulder)
    pole = Vector(elbow)
    target = stage.pivot(label + " wrist target", wrist, root)
    upper = stage.pivot(label + " humerus", shoulder, root)
    lower = stage.pivot(label + " forearm", elbow, root)
    upper_len, lower_len = (.350, .285) if stripe else (0.35, 0.34)
    if stripe:
        if label.endswith("right"):
            shoulder.y -= .075
        else:
            shoulder.y -= .023
        stage.oval((0,0,.018),(.075,.072,.072),jacket,parent=upper,name=label+" shoulder")
        stage.oval((0,0,0),(.056,.056,.055),jacket,parent=lower,name=label+" elbow")
        stage.tube((0,0,lower_len-.030),(0,0,lower_len-.003),.042,jacket,
                   end_radius=.038,sides=9,parent=lower,name=label+" cuff")
    for link, length, radius in ((upper, upper_len, 0.073 if stripe else .077),
                                 (lower, lower_len, 0.052 if stripe else .057)):
        stage.tube((0, 0, 0), (0, 0, length), radius, jacket, end_radius=radius*0.73,
                   sides=9, parent=link, name=label + " sleeve")
        if stripe:
            for dx in (-0.016, 0.016):
                stage.tube((dx, -radius*0.92, 0), (dx, -radius*0.66, length),
                           0.006, stripe, parent=link)
    sign = 1 if wrist[0] > shoulder.x else -1
    knuckles = []
    if stripe:
        if label.endswith("right"):
            picking_hand(stage,target,skin)
        else:
            knuckles = fretting_hand(stage,target,skin)
    else:
        stage.oval((0,0,0), (0.049,0.030,0.035), skin, parent=target, name=label+" palm")
        gripping = label == "Санька right"
        for i in range(4):
            if gripping:
                # Four curled pads follow the outside of the hexagonal shaft.
                from math import cos
                z=(i-1.5)*0.015
                previous=(0.030,-0.006,z)
                for j in range(7):
                    angle=pi+0.38*j
                    point=(0.068+0.025*cos(angle),0.018+0.025*sin(angle),z)
                    stage.tube(previous,point,0.0068,skin,parent=target)
                    previous=point
                continue
            joint = stage.pivot(label+" knuckle", (sign*0.032, -0.011, (i-1.5)*0.014), target)
            knuckles.append(joint)
            stage.tube((0,0,0),(sign*(0.044-abs(i-1)*0.004),0.014,-0.003),
                       0.009, skin, parent=joint, end_radius=0.007)
        stage.tube((sign*0.006,0.005,0.018),(sign*0.045,0.038,0.024),0.013,skin,parent=target)

    def pose(frame, at, lift=0.0, curl=0.0, wrist_angle=None):
        base = shoulder + Vector((0,0,lift))
        aim = Vector(at)-base
        length = aim.length
        if not abs(upper_len-lower_len) < length < upper_len+lower_len:
            raise ValueError(f"{label}: unreachable wrist at frame {frame}")
        axis = aim.normalized()
        guide = pole-base
        normal = (guide-axis*guide.dot(axis)).normalized()
        along = (upper_len**2-lower_len**2+length**2)/(2*length)
        bend = base+axis*along+normal*(upper_len**2-along**2)**0.5
        for link, start, end in ((upper,base,bend),(lower,bend,Vector(at))):
            link.location = start
            link.rotation_euler = (end-start).to_track_quat("Z","Y").to_euler("XYZ",link.rotation_euler)
            for channel in ("location","rotation_euler"):
                link.keyframe_insert(data_path=channel,frame=frame)
        target.location = at
        target.keyframe_insert(data_path="location",frame=frame)
        if wrist_angle is not None:
            target.rotation_euler.y = wrist_angle
            target.keyframe_insert(data_path="rotation_euler",frame=frame)
        for i, joint in enumerate(knuckles):
            # Lift the fingertips off the strings while the left hand changes position.
            joint.rotation_euler.z = curl*(.16+.035*i) if stripe else sign*(curl+0.035*i)
            joint.keyframe_insert(data_path="rotation_euler",frame=frame)
    return pose


def character(stage, name, at, yaw, colors, *, seated=False, arms=None, tracksuit=False):
    skin, cheek, hair, jacket, seam, trousers = [
        material(name + " / " + label, color)
        for label, color in zip(("skin", "cheek", "hair", "jacket", "seam", "trousers"), colors)
    ]
    if name == "Молодой Вован":
        jacket = textured_material(
            "Молодой Вован / Nano Banana olympika",
            "assets/nanobanana/ep01/vovan_olympika.png",
            colors[3],
            scale=(2.0, 2.0, 2.0),
            roughness=0.68,
        )
    eye = material(name + " / eye", "2a211f")
    white = material(name + " / off white", "dcd0a8")
    sole = material(name + " / outsole", "22262b")
    root = stage.pivot(name, at)
    root.rotation_euler.z = yaw

    hip = 0.64 if seated else 0.94
    shoulder = hip + 0.49
    chest = stage.pivot(name + " breathing", (0,0,0), root)
    stage.loft(name + " jacket", [(0, 0, hip, 0.23, 0.145),
                                 (0, 0, hip + 0.19, 0.22, 0.151),
                                 (0, 0.01, shoulder, 0.29, 0.155),
                                 (0, 0.02, shoulder + 0.040, 0.15, 0.13)],
               jacket, sides=8, parent=chest)
    stage.box((0, -0.145, hip + 0.245), (0.014, 0.016, 0.48), seam, parent=chest)
    stage.box((-0.125, -0.132, shoulder - 0.12), (0.092, 0.012, 0.035),
              white if tracksuit else seam, parent=chest, name="Chest patch")
    if name == "Димон":
        dimon_print = textured_material(
            "Димон / Nano Banana Murino print",
            "assets/nanobanana/ep01/dimon_hoodie.png",
            colors[3],
            roughness=0.75,
            projection="FLAT",
        )
        stage.box((0.0, -0.155, hip + 0.27), (0.28, 0.008, 0.28), dimon_print, parent=chest, name="Dimon hoodie print")
    elif name == "Санька":
        seryoga_print = textured_material(
            "Санька / Nano Banana Expert print",
            "assets/nanobanana/ep01/seryoga_hoodie.png",
            colors[3],
            roughness=0.75,
            projection="FLAT",
        )
        stage.box((0.0, -0.155, hip + 0.27), (0.28, 0.008, 0.28), seryoga_print, parent=chest, name="Seryoga hoodie print")
    stage.tube((0, 0, shoulder - 0.01), (0, 0, shoulder + 0.057),
               0.113, seam, parent=chest, name="Collar")

    if tracksuit:
        for side in (-1,1):
            stage.tube((side*0.015,-0.151,hip+0.29),(side*0.20,-0.096,hip+0.41),
                       0.014,white,parent=chest)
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

    head = stage.pivot(name + " head", (0, 0.010, shoulder + 0.155), chest)
    skull = stage.pivot(name + " skull", (0, -0.026, 0.085), head)
    if name != "Димон":
        stage.loft(name + " haircut", [(0, 0.022, 0.051, 0.162, 0.139),
                                        (0, 0.011, 0.141, 0.156, 0.143),
                                        (0, 0.018, 0.175, 0.092, 0.094)],
                   hair, sides=10, parent=skull)
    if name=="Димон":
        knit=material("Dimon / ribbed wool","303750",weather=34)
        stage.loft("Folded beanie",[(0,0,0.052,0.166,0.142),(0,0,0.102,0.171,0.150),
                                   (0,0.018,0.180,0.151,0.128),(0.018,0.032,0.206,0.085,0.074)],
                   knit,sides=12,parent=skull)
    if name=="Димон":
        skull.scale=(0.93,0.98,1.07)
        stage.oval((0,0.088,shoulder-0.016),(0.218,0.168,0.10),jacket,parent=chest)
    elif not seated:
        skull.scale=(1.05,0.98,0.98)
    face(stage,name,skull,head,chest,skin,cheek,hair,eye)
    for side in (-1,1):
        stage.tube((side*0.05,-0.118,shoulder+0.045),
                   (side*0.115,-0.137,shoulder-0.05),0.020,seam,end_radius=0.009,parent=chest)
        stage.tube((side*0.18,-0.095,hip+0.19),(side*0.105,-0.137,hip+0.11),
                   0.008,seam,parent=chest)
    joints = []
    for side, (elbow, wrist) in zip((-1, 1), arms):
        joints.append(arm(stage, root, name + (" right" if side == -1 else " left"),
                          (side * 0.25, 0, shoulder - 0.045), elbow, wrist,
                          jacket, skin, white if tracksuit else None))
    start, last = (1051,1500) if seated else (1,450)
    for frame in range(start,last+15,14):
        chest.location.z = 0.009*sin(frame/17)
        chest.rotation_euler.y = 0.009*sin(frame/21)
        for channel in ("location","rotation_euler"):
            chest.keyframe_insert(data_path=channel,frame=frame)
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
    instrument = stage.pivot("Acoustic guitar", (-0.112, -0.302, 0.843), root)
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
    stage.box((0, -0.045, 0.378), (0.063, 0.047, 0.41), dark, parent=instrument)
    stage.box((0, -0.06, 0.624), (0.115, 0.039, 0.13), caramel, parent=instrument)
    for index in range(8):
        stage.box((0, -0.073, 0.16 + 0.055 * index), (0.064, 0.009, 0.004),
                  brass, parent=instrument, name="Fret")
    for index in range(6):
        x = (index - 2.5) * 0.0085
        stage.tube((x * 2, -0.091, -0.157), (x, -0.083, 0.662), 0.002,
                   brass, sides=4, parent=instrument, name="String")
        sign = (-1) ** index
        stage.box((sign * 0.069, -0.06, 0.581 + 0.033 * (index // 2)),
                  (0.037, 0.043, 0.02), brass, parent=instrument, name="Tuning key")
    return instrument


def vovan(stage, at):
    root, head, (strumming, fingering) = character(
        stage, "Молодой Вован", at, -0.09,
        ("de9d77", "ac634d", "362922", "1d6266", "c4d8be", "273644"),
        seated=True, tracksuit=True,
        arms=(((-.53,-.62,1.11),(-.15,-.441,.94)),
              ((.44,-.11,.70),(.26,-.301,.982))))
    instrument=guitar(stage, root)
    nod(head, ((1051, 13, 16), (1117, 4, 7), (1200, 15, 19), (1290, 6, 3),
               (1385, 16, 14), (1500, 11, 12)))
    animate_player(instrument,strumming,fingering)
