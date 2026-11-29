"""2026 storeroom and the cassette-to-courtyard match cut."""

from math import radians, sin, cos, pi
from ep01_cassette import cassette
from random import Random

from ep01_characters import character, nod
from ep01_geometry import Set, material, textured_material


def storeroom(scene, font, title_colors):
    stage = Set(scene, "2026 / Студия в Мурино")
    rng = Random(2026)
    wall = textured_material(
        "Room / 2026 modern wallpaper",
        "assets/nanobanana/ep01/room_2026_wallpaper.png",
        "3c424b",
        scale=(2.4, 2.4, 2.4),
        roughness=0.88,
    )
    floor = textured_material(
        "Room / 2026 oak laminate",
        "assets/nanobanana/ep01/desk_2026_oak.png",
        "8a684d",
        scale=(4.0, 4.0, 1.0),
        roughness=0.65,
    )
    wood = textured_material(
        "Room / 2026 desk oak",
        "assets/nanobanana/ep01/desk_2026_oak.png",
        "b38a66",
        scale=(1.5, 1.5, 1.5),
        roughness=0.60,
    )
    dark_wood = material("Room / matte loft charcoal", "242830", weather=8)
    cream = material("Room / dirty ivory", "e2dcc8", weather=12)
    dark = material("Room / matte black", "1c1f24", weather=10)
    steel = material("Room / brushed steel", "424a52", weather=15, metal=0.55)
    aluminum = material("Room / brushed aluminum", "b8b2a6", weather=25, metal=0.35)
    teal = material("Room / slate teal accent", "2f5d62", weather=10)
    rust = material("Room / terracotta accent", "a85640", weather=10)
    led_cyan = material("Room / 2026 LED cyan", "5ce1e6", glow=2.6)
    led_warm = material("Room / 2026 LED warm", "ffcf85", glow=2.4)
    light_glass = material("Room / amber lamp", "ffcf85", glow=3.2)
    signal = material("Room / tuner and power indicator", "f48a45", glow=2)
    paper = material("Room / crisp paper", "dcd6c4")
    stage.box((0, 0, -0.082), (7.2, 12, 0.16), floor)
    stage.box((0, -0.3, 3.76), (9, 11, 0.12), cream)
    stage.box((0, 2.15, 1.85), (7.2, 0.21, 3.7), wall)
    stage.box((-2.25, 0.0, 1.85), (0.16, 4.4, 3.7), wall)
    stage.box((2.32, 1.02, 1.85), (0.13, 2.2, 3.7), teal)
    stage.box((0, 2.01, 0.09), (5.6, 0.11, 0.16), dark_wood)

    # Proper 2026 enclosed modern bookcase with side walls, back panel, LED strip & vertical books
    bk_x, bk_y = 1.20, 1.68
    stage.box((bk_x, bk_y + 0.26, 1.65), (2.18, 0.04, 2.72), dark_wood, name="Bookcase back")
    for sx in (bk_x - 1.07, bk_x + 1.07):
        stage.box((sx, bk_y, 1.65), (0.055, 0.56, 2.72), wood, name="Bookcase side")
    stage.box((bk_x, bk_y, 3.00), (2.20, 0.58, 0.055), wood, name="Bookcase top")
    stage.box((bk_x, bk_y, 0.30), (2.20, 0.58, 0.055), wood, name="Bookcase base")
    book_palette = (teal, rust, paper, dark_wood, led_cyan)
    for level in (0.86, 1.48, 2.17, 2.79):
        stage.box((bk_x, bk_y, level), (2.12, 0.54, 0.048), wood, name="Bookcase shelf")
        stage.box((bk_x, bk_y + 0.21, level - 0.032), (2.04, 0.015, 0.015), led_warm, name="Shelf LED")
        # Vertical rows of modern books & collectibles
        bx = bk_x - 0.92
        while bx < bk_x + 0.88:
            if rng.random() < 0.78:
                bw = rng.uniform(0.038, 0.068)
                bh = rng.uniform(0.24, 0.36)
                stage.box((bx, bk_y - 0.04, level + 0.025 + bh / 2),
                          (bw, 0.24, bh), rng.choice(book_palette),
                          yaw=rng.uniform(-0.04, 0.04), name="Book")
                bx += bw + 0.012
            else:
                bx += rng.uniform(0.12, 0.26)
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
    # Modern 2026 loft desk with steel legs, oak top, desk mat, LED accent & coffee mug
    for x in (-0.82, 0.82):
        for y in (-0.54, 0.26):
            stage.box((x, y, 0.49), (0.055, 0.055, 0.98), steel, name="Desk steel leg")
        stage.box((x, -0.14, 0.22), (0.045, 0.84, 0.045), steel, name="Desk crossbar")
    stage.box((0, -0.14, 1.025), (1.92, 1.24, 0.065), wood, parent=stage.root, name="Modern 2026 oak desk")
    stage.box((0, -0.16, 1.060), (1.26, 0.68, 0.006), dark_wood, parent=stage.root, name="Desk mat")
    stage.box((0, 0.46, 1.015), (1.88, 0.018, 0.018), led_cyan, name="Desk LED strip")
    stage.tube((0.68, -0.32, 1.06), (0.68, -0.32, 1.18), 0.052, cream, sides=14, name="Coffee mug")

    radio = Set(scene,"Tape recorder", offset=(-0.26,-0.42,0.247))
    radio.root.scale = (0.77,)*3
    # The cassette sits in front of a metal tape deck, with the spool visible from above.
    radio.box((-0.09, 0.005, 1.278), (1.04, 0.34, 0.385), dark)
    radio.box((-0.09, -0.17, 1.281), (1.035, 0.039, 0.365), aluminum)
    radio.box((-0.095, -0.194, 1.265), (0.40, 0.017, 0.206), steel)
    radio.box((-0.095, -0.204, 1.277), (0.27, 0.012, 0.109), dark)
    radio.box((-0.095, -0.212, 1.293), (0.20, 0.009, 0.022), cream)
    for x in (-0.448, 0.277):
        radio.tube((x, -0.198, 1.277), (x, -0.212, 1.277), 0.12, steel,
                   sides=16, name="Speaker surround")
        radio.tube((x, -0.209, 1.277), (x, -0.222, 1.277), 0.106, dark, sides=16)
        for row in range(-3, 4):
            radio.box((x, -0.225, 1.277 + row * 0.024),
                      (0.176 - abs(row) * 0.022, 0.011, 0.008), steel)
    for index in range(6):
        radio.box((-0.28 + index * 0.071, -0.075, 1.486),
                  (0.058, 0.116, 0.027), dark, name="Transport key")
    radio.box((-0.095, -0.214, 1.399), (0.37, 0.013, 0.044), dark)
    for index in range(15):
        radio.box((-0.257 + index * 0.023, -0.225, 1.396),
                  (0.003, 0.005, 0.015 if index % 3 == 0 else 0.008), cream)
    radio.box((-0.03, -0.228, 1.400), (0.009, 0.006, 0.026), signal)
    radio.tube((0.36, 0.073, 1.462), (0.56, 0.078, 1.94), 0.009, aluminum)

    radio.finish()
    cassette(stage,font,dark,cream,aluminum)
    _, dimon, (rest, gesture) = character(stage, "Димон", (-0.72,0.58,0),0.16,
        ("dfab88","b27667","3d2c29","494c79","918296","343440"),
        arms=(((-0.46,0.11,1.16),(-0.25,-0.11,0.99)),
              ((0.39,-0.15,1.17),(0.31,-0.25,1.35))))
    _, sergey, (grip, flick) = character(stage,"Серёга",(0.34,0.49,0),0,
        ("d3a479","9b5943","2e2622","944937","c48666","373d49"),
        arms=(((-0.44,-0.20,1.26),(-0.228,-0.44,1.435)),
              ((0.50,-0.22,1.31),(0.18,-0.44,1.56))))
    nod(dimon, ((1,12,-15),(82,19,-30),(150,4,-12),(221,12,-6),(310,22,-19),(450,13,-16)))
    nod(sergey, ((1,17,4),(100,12,24),(178,22,-2),(255,10,7),(350,20,9),(450,16,3)))
    for frame in range(1,454,4):
        beat=sin(frame/18)
        lift=0.008*sin(frame/17)
        rest(frame,(-0.25,-0.09,1.18+lift),lift,0.32)
        gesture(frame,(0.30,-0.28,1.39+0.065*beat),lift,0.35+0.2*beat)
        grip(frame,(-0.228,-0.448,1.437),lift,0.63)
        phase=(frame-1)*pi/40
        contact=max(0,-cos(phase))**8
        edge_x=0.18-0.238*cos(phase)+0.024*sin(phase)
        edge_y=0.06-0.238*sin(phase)-0.024*cos(phase)
        flick(frame,(0.19+(edge_x+0.069-0.34-0.19)*contact,
                    -0.54+(edge_y-0.49+0.54)*contact,
                    1.604+0.019*(1-contact)),lift,0.20)

    stage.tube((-1.56, 1.54, 3.06), (-1.56, 1.54, 2.83), 0.083, steel)
    stage.tube((-1.56, 1.54, 2.83), (-1.56, 1.54, 2.64), 0.095, steel,
               end_radius=0.26)
    stage.oval((-1.56, 1.54, 2.627), (0.13, 0.13, 0.061), light_glass)
    stage.light("Amber work light", "AREA", (-1.58, -1.53, 3.13), (0, 0, 1.0), "b4d6f4", 255, 2.4)
    stage.light("Cold light from the door", "AREA", (1.9, -2.10, 2.52), (0, 0.46, 1.2),
                "789fe0", 175, 2.3)
    stage.light("Practical bounce", "POINT", (-1.55, 1.53, 2.51), (0, 0, 1), "ffb46a", 62, 0.4)
    stage.light("Table bounce", "AREA", (-0.17, -1.46, 1.8), (0.15, -0.1, 1.1),
                "f1cbab", 18, 1.2)

    hook=stage.camera("01 / Захват",36,(
        (1,(-0.34,-2.68,2.09),(0.10,0.06,1.50)),
        (18,(0.19,-0.70,2.23),(0.16,0.06,1.54)),
        (47,(0.21,-0.70,2.20),(0.19,0.06,1.55)),
        (75,(0.15,-0.71,2.17),(0.13,0.06,1.55))))
    wide=stage.camera("02 / Свидетели",43,(
        (76,(-0.17,-3.69,1.95),(-0.12,0.38,1.42)),
        (158,(0.08,-3.69,1.80),(-0.13,0.41,1.39))))
    stage.title(wide,("2026 //","КАССЕТА И КАРАНДАШ"),font,*title_colors,show=91,hide=144)
    stage.camera("03 / Димон",39,(
        (159,(-1.14,-1.28,1.74),(-0.40,0.51,1.56)),
        (237,(-0.82,-1.48,1.78),(-0.41,0.50,1.55))))
    stage.camera("04 / Пальцы",44,(
        (238,(0.72,-0.94,1.95),(0.17,0.06,1.52)),
        (317,(0.53,-0.78,2.10),(0.17,0.06,1.52))))
    stage.camera("05 / Ответ",43,(
        (318,(0.59,-1.64,1.82),(0.31,0.36,1.53)),
        (397,(0.47,-1.58,1.87),(0.26,0.32,1.53))))
    portal=stage.camera("06 / Сквозь свободную бобину",25,(
        (398,(0.023,-0.36,2.27),(0.020,0.06,1.56)),
        (432,(0.020,0.051,1.79),(0.020,0.060,1.56)),
        (450,(0.020,0.060,1.535),(0.020,0.0601,1.49))))
    portal.data.clip_start=0.001
    stage.finish()
    return hook
