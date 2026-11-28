"""2026 storeroom and the cassette-to-courtyard match cut."""

from math import radians
from random import Random

from ep01_characters import character, nod
from ep01_geometry import Set, material


def storeroom(scene, font, title_colors):
    stage = Set(scene, "2026 / Кладовка")
    rng = Random(2026)
    wall = material("Room / stained olive plaster", "5d6051", weather=9)
    floor = material("Room / lacquered hardboard", "4d3b33", weather=24)
    wood = material("Room / bench plywood", "93664c", weather=19)
    dark_wood = material("Room / cut plywood edges", "55362a", weather=27)
    cream = material("Room / dirty ivory", "c0ac80", weather=35)
    dark = material("Room / aged rubber", "282427", weather=27)
    steel = material("Room / blued steel", "515b61", weather=32, metal=0.4)
    aluminum = material("Room / brushed aluminum", "b3aa9a", weather=48, metal=0.25)
    teal = material("Room / painted teal", "3e655f", weather=15)
    rust = material("Room / carton", "a06f54", weather=18)
    light_glass = material("Room / amber lamp", "ffcf85", glow=3)
    signal = material("Room / tuner and power indicator", "f48a45", glow=2)
    paper = material("Room / faded paper", "ad9970")
    stage.box((0, 0, -0.082), (7.2, 12, 0.16), floor)
    stage.box((0, -0.3, 3.76), (9, 11, 0.12), wall)
    stage.box((0, 2.15, 1.85), (7.2, 0.21, 3.7), wall)
    stage.box((-2.25, 0.0, 1.85), (0.16, 4.4, 3.7), wall)
    stage.box((2.32, 1.02, 1.85), (0.13, 2.2, 3.7), teal)
    stage.box((0, 2.01, 0.16), (5.6, 0.11, 0.25), dark_wood)
    for level in (0.86, 1.48, 2.17, 2.79):
        stage.box((1.2, 1.66, level), (2.12, 0.57, 0.075), dark_wood)
        for x in (0.20, 2.22):
            stage.box((x, 1.42, level + 0.1), (0.054, 0.055, 0.85), steel)
        for x in (0.51, 1.08, 1.69):
            height = rng.uniform(0.16, 0.38)
            stage.box((x, 1.65, level + 0.035 + height / 2),
                      (rng.uniform(0.27, 0.49), 0.35, height),
                      rng.choice((teal, rust, paper, dark)), yaw=rng.uniform(-0.08, 0.09))
    stage.box((-1.49, 1.955, 1.52), (0.72, 0.055, 1.04), teal)
    stage.box((-1.49, 1.923, 1.52), (0.63, 0.027, 0.94), paper)
    stage.text("Wall calendar", "2026", font, dark, (-1.49, 1.90, 1.87), 0.37, wall=True)
    for row in range(4):
        for col in range(7):
            stage.box((-1.72 + col * 0.075, 1.901, 1.55 - row * 0.115),
                      (0.030, 0.012, 0.026), rust if col > 4 else dark_wood)
    for a, b in (((-1.15, 1.98, 2.28), (-1.15, 1.98, 3.39)),
                 ((-1.15, 1.98, 3.39), (2.12, 1.98, 3.39))):
        stage.tube(a, b, 0.025, steel)
    stage.box((-1.15, 1.96, 2.36), (0.23, 0.11, 0.31), steel)
    stage.box((-1.15, 1.891, 2.39), (0.13, 0.031, 0.19), cream)
    for x in (-0.76, 0.76):
        for y in (-0.52, 0.24):
            stage.box((x, y, 0.51), (0.11, 0.11, 1.01), dark_wood)
        stage.box((x, -0.12, 0.36), (0.085, 0.81, 0.085), dark_wood)
    stage.box((0, -0.14, 1.031), (1.84, 1.20, 0.082), wood)
    stage.box((0, -0.736, 1.027), (1.84, 0.022, 0.067), dark_wood)

    # The cassette sits in front of a metal tape deck, with the spool visible from above.
    stage.box((-0.09, 0.005, 1.278), (1.04, 0.34, 0.385), dark)
    stage.box((-0.09, -0.17, 1.281), (1.035, 0.039, 0.365), aluminum)
    stage.box((-0.095, -0.194, 1.265), (0.40, 0.017, 0.206), steel)
    stage.box((-0.095, -0.204, 1.277), (0.27, 0.012, 0.109), dark)
    stage.box((-0.095, -0.212, 1.293), (0.20, 0.009, 0.022), cream)
    for x in (-0.448, 0.277):
        stage.tube((x, -0.198, 1.277), (x, -0.212, 1.277), 0.12, steel,
                   sides=16, name="Speaker surround")
        stage.tube((x, -0.209, 1.277), (x, -0.222, 1.277), 0.106, dark, sides=16)
        for row in range(-3, 4):
            stage.box((x, -0.225, 1.277 + row * 0.024),
                      (0.176 - abs(row) * 0.022, 0.011, 0.008), steel)
    for index in range(6):
        stage.box((-0.28 + index * 0.071, -0.075, 1.486),
                  (0.058, 0.116, 0.027), dark, name="Transport key")
    stage.box((-0.095, -0.214, 1.399), (0.37, 0.013, 0.044), dark)
    for index in range(15):
        stage.box((-0.257 + index * 0.023, -0.225, 1.396),
                  (0.003, 0.005, 0.015 if index % 3 == 0 else 0.008), cream)
    stage.box((-0.03, -0.228, 1.400), (0.009, 0.006, 0.026), signal)
    stage.tube((0.36, 0.073, 1.462), (0.56, 0.078, 1.94), 0.009, aluminum)

    cassette_x, cassette_y, cassette_z = 0.19, -0.52, 1.084
    stage.box((cassette_x, cassette_y, cassette_z), (0.35, 0.224, 0.039), dark)
    stage.box((cassette_x, cassette_y, 1.105), (0.324, 0.174, 0.005), cream)
    stage.box((cassette_x, cassette_y + 0.051, 1.110), (0.313, 0.019, 0.005), rust)
    stage.box((cassette_x, cassette_y - 0.041, 1.110), (0.257, 0.031, 0.005), teal)
    stage.text("Cassette side", "A", font, dark, (0.058, -0.58, 1.116), 0.025, size=0.022)
    for x in (0.102, 0.276):
        stage.tube((x, cassette_y, 1.109), (x, cassette_y, 1.114), 0.050, dark, sides=14)
        stage.tube((x, cassette_y, 1.114), (x, cassette_y, 1.120), 0.036, steel, sides=12)
    stage.box((cassette_x, cassette_y, 1.115), (0.080, 0.028, 0.009), dark)
    stage.tube((0.102, cassette_y, 1.120), (0.102, cassette_y, 1.124), 0.021, dark)
    spindle = stage.pivot("Cassette spool and pencil", (0.276, cassette_y, 1.12))
    pencil = material("Room / yellow pencil lacquer", "d69843")
    stage.tube((0, 0, 0), (0, 0, 0.295), 0.022, pencil, sides=6, parent=spindle)
    stage.box((0, -0.021, 0.14), (0.007, 0.005, 0.24), dark_wood, parent=spindle)
    stage.tube((0, 0, 0.295), (0, 0, 0.351), 0.022, wood, end_radius=0.003,
               sides=6, parent=spindle)
    stage.tube((0, 0, 0.341), (0, 0, 0.363), 0.007, dark, end_radius=0.001,
               sides=6, parent=spindle)
    for i in range(6):
        tooth = stage.pivot("Spool tooth", (0, 0, 0), spindle)
        tooth.rotation_euler.z = radians(i * 60)
        stage.box((0.027, 0, 0.009), (0.018, 0.009, 0.006), cream, parent=tooth)
    for frame, turns in ((1, 0), (181, 0.23), (225, 0.8), (272, 1.4),
                         (308, 1.77), (337, 2.1), (399, 3.7), (450, 5.1)):
        spindle.rotation_euler.z = turns * 6.283185307
        spindle.keyframe_insert(data_path="rotation_euler", frame=frame)

    _, dimon, _ = character(stage, "Димон", (-0.57, 0.40, 0), 0.31,
                            ("dfab88", "b27667", "3d2c29", "605475", "918296", "343440"),
                            arms=(((-0.33, -0.16, 1.03), (-0.23, -0.18, 0.98)),
                                  ((0.37, -0.26, 1.20), (0.43, -0.43, 1.47))))
    _, sergey, (rewinding, _) = character(stage, "Серёга", (0.65, 0.37, 0), -0.10,
                                          ("d3a479", "9b5943", "2e2622", "854a38",
                                           "c48666", "373d49"),
                                          arms=(((-0.37, -0.45, 1.22), (-0.29, -0.91, 1.43)),
                                                ((0.22, -0.21, 1.01), (0.12, -0.27, 1.06))))
    nod(dimon, ((1, 11, -8), (83, 16, -24), (151, 5, 7), (220, 23, -10), (450, 18, -5)))
    nod(sergey, ((1, 16, 6), (110, 8, 24), (185, 22, -6), (270, 18, 1), (450, 23, 12)))
    for frame in range(1, 451, 17):
        rewinding.rotation_euler.y = 0.048 * (-1) ** ((frame - 1) // 17)
        rewinding.keyframe_insert(data_path="rotation_euler", frame=frame)

    stage.tube((-1.56, 1.54, 3.06), (-1.56, 1.54, 2.83), 0.083, steel)
    stage.tube((-1.56, 1.54, 2.83), (-1.56, 1.54, 2.64), 0.095, steel,
               end_radius=0.26)
    stage.oval((-1.56, 1.54, 2.627), (0.13, 0.13, 0.061), light_glass)
    stage.light("Amber work light", "AREA", (-1.58, -1.53, 3.13), (0, 0, 1.0), "ffcc96", 465, 2.4)
    stage.light("Cold light from the door", "AREA", (1.9, -2.10, 2.52), (0, 0.46, 1.2),
                "8aafe0", 315, 2.3)
    stage.light("Practical bounce", "POINT", (-1.55, 1.53, 2.51), (0, 0, 1), "ffb46a", 62, 0.4)
    stage.light("Table bounce", "AREA", (-0.17, -1.46, 1.8), (0.15, -0.1, 1.1),
                "f1cbab", 18, 1.2)

    wide = stage.camera("01 / Кладовка", 47, (
        (1, (-0.33, -5.5, 2.25), (0.04, 0.43, 1.47)),
        (185, (0.10, -4.56, 2.10), (0.04, 0.47, 1.41)),
    ))
    stage.title(wide, ("2026 //", "КАССЕТА И КАРАНДАШ"), font, *title_colors,
                show=28, hide=148)
    stage.camera("02 / Кассетник", 47, (
        (186, (-0.76, -2.24, 2.20), (0.04, -0.07, 1.28)),
        (335, (0.56, -1.87, 1.93), (0.09, -0.22, 1.23)),
    ))
    stage.camera("03 / Катушка", 55, (
        (336, (-0.02, -1.24, 1.88), (0.21, -0.51, 1.20)),
        (424, (0.20, -0.99, 1.73), (0.276, -0.53, 1.143)),
        (450, (0.244, -0.712, 1.61), (0.276, -0.52, 1.125)),
    ))
    stage.finish()
    return wide
