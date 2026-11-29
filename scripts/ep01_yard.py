"""The 1999 courtyard, garage row, entrance and final crane move."""

from math import cos, radians, sin
from random import Random

from ep01_animals import bench_cat, flight, yard_dog
from ep01_mural import garage_piece
from ep01_weather import flurries, sky, snow_cover
from ep01_characters import vovan
from ep01_street import hatchback, utility_details
from ep01_geometry import Set, material


def facade(stage, center, front, floor_count, palette, rng, *, entrance=False):
    concrete, faded, seam, white, glass, shade, amber, steel = palette
    span = 12.8
    story = 2.54
    height = floor_count * story
    stage.box((center, front + 1.44, height / 2), (span, 2.88, height), concrete)
    stage.box((center, front + 1.44, height + 0.08), (span + 0.23, 3.04, 0.16), steel)
    stage.box((center, front - 0.05, 0.38), (span, 0.15, 0.76), seam)
    for level in range(floor_count):
        datum = level * story
        stage.box((center, front - 0.016, datum + 0.07), (span, 0.033, 0.028), seam)
        for column in range(7):
            x = center + (column - 3) * 1.77
            if entrance and level == 0 and column in (2,3):
                continue
            w = 0.62 if column == 3 else 1.13
            z = datum + (1.81 if column == 3 else 1.68)
            stage.box((x, front - 0.03, z), (w + 0.13, 0.070, 1.24), faded)
            stage.box((x, front - 0.079, z), (w, 0.08, 1.10), white)
            for dx in (-0.244, 0.244):
                stage.box((x + dx * w, front - 0.126, z + 0.015),
                          (w * 0.44, 0.022, 0.99), rng.choices(
                              (glass, shade, amber), weights=(4, 4, 5), k=1)[0])
            stage.box((x, front - 0.14, z - 0.54), (w + 0.16, 0.18, 0.064), white)
            if level > 0 and column in (1, 5):
                stage.box((x, front - 0.39, z - 0.58), (1.47, 0.89, 0.092), seam)
                stage.box((x, front - 0.791, z - 0.27), (1.44, 0.07, 0.57), faded)
                stage.box((x, front - 0.791, z + 0.055), (1.52, 0.083, 0.055), steel)
        for col in range(6):
            x = center + (col - 2.5) * 1.77
            stage.box((x, front - 0.009, datum + story / 2), (0.016, 0.021, story), seam)
    for x in (center - 3.5, center + 2.25):
        stage.tube((x, front + 0.7, height), (x, front + 0.7, height + 1.19), 0.021, steel)
        for index in range(4):
            z = height + 0.64 + index * 0.155
            stage.tube((x - 0.32 + index * 0.045, front + 0.7, z),
                       (x + 0.32 - index * 0.045, front + 0.7, z), 0.012, steel)


def garages(stage, rng, concrete, seam, colors, roof, steel, rust):
    masonry = material("Garage / red brick","ac7151",weather=8)
    for bay in range(5):
        y = -10.3 + bay * 2.85
        door = colors[rng.randrange(len(colors))]
        height = 2.10 + rng.choice((0.0, 0.14))
        stage.box((5.02, y, height / 2), (2.82, 2.82, height), concrete)
        roof_panel=stage.pivot("Sheet roof / fall to rear",(4.96,y,height+0.14))
        roof_panel.rotation_euler.y=0.075
        stage.box((0,0,0),(3.06,2.86,0.12),roof,parent=roof_panel)
        stage.box((3.22,y,0.042),(0.65,2.74,0.10),concrete)
        for row in range(14):
            for side in (-1,1):
                stage.box((3.53,y+side*1.338,row*0.146+0.07),
                          (0.17,0.15,0.132),masonry if bay%2==0 else seam)
        if bay%2==0:
            for course in range(14):
                for brick in range(8):
                    x=3.69+(brick+0.5*(course%2))*0.351
                    stage.box((x,y+1.418,course*0.15+0.073),
                              (0.337,0.028,0.138),masonry)
        stage.box((3.32,y+0.73,1.70),(0.10,0.44,0.28),seam)
        for j in range(5):
            stage.box((3.258,y+0.73,1.60+j*0.046),(0.041,0.41,0.017),steel)
        for j in range(7):
            stage.box((3.341,y-0.87+j*0.24,0.23+(j%3)*0.08),
                      (0.015,0.015,0.20+(j%3)*0.16),rust)
        stage.tube((3.27,y+0.07,1.02),(3.27,y+0.07,1.10),0.013,steel)
        stage.tube((3.27,y+0.07,1.10),(3.27,y+0.13,1.10),0.013,steel)
        stage.tube((3.27,y+0.13,1.10),(3.27,y+0.13,1.02),0.013,steel)
        stage.box((3.54, y, height * 0.46), (0.19, 2.67, height * 0.86), seam)
        stage.box((3.43, y, height * 0.46), (0.09, 2.50, height * 0.80), door)
        for index in range(24):
            stage.box((3.372, y + (index - 11.5) * 0.099, height * 0.46),
                      (0.048, 0.028, height * 0.77), door)
        stage.box((3.33, y, height * 0.46), (0.038, 0.033, height * 0.79), seam)
        stage.box((3.29, y + 0.11, 1.05), (0.067, 0.237, 0.044), steel)
        stage.box((3.266, y + 0.075, 0.998), (0.052, 0.064, 0.083), rust)
        for dx in (-1.13, 1.13):
            for z in (0.35, height - 0.39):
                stage.box((3.30, y + dx, z), (0.09, 0.128, 0.051), rust)


def tree(stage, rng, x, y, height, bark, leaves):
    stage.tube((x, y, 0.0), (x + 0.11, y - 0.13, height * 0.81),
               0.13, bark, end_radius=0.05, sides=6)
    for j in range(6):
        a=j*1.047
        stage.tube((x,y,0.27),(x+0.39*cos(a),y+0.39*sin(a),-0.019),
                   0.084,bark,end_radius=0.018,sides=6)
    for index in range(7):
        angle = index * 2.399
        spread = rng.uniform(0.42, 0.91)
        tip = (x + cos(angle) * spread, y + sin(angle) * spread,
               height * rng.uniform(0.66, 0.97))
        stage.tube((x + 0.06, y - 0.09, height * rng.uniform(0.41, 0.59)),
                   tip, 0.054, bark, end_radius=0.024, sides=6)
        # A few copper leaves cling to the tips after the first frost.
        for j in range(3):
            direction=angle+(j-1)*0.94
            fork=(tip[0]+0.46*cos(direction),tip[1]+0.46*sin(direction),tip[2]+0.40)
            stage.tube(tip,fork,0.031,bark,end_radius=0.012,sides=6)
            for k in (-1,1):
                end=(fork[0]+.27*cos(direction+k*.68),fork[1]+.27*sin(direction+k*.68),
                     fork[2]+.22+.06*k)
                stage.tube(fork,end,.012,bark,end_radius=.003,sides=5)
                if (index+j+k)%4==0:
                    for n in range(4):
                        a = direction + n * 2.1
                        dx, dy = .085*cos(a), .085*sin(a)
                        x0, y0, z0 = end[0]-.16*n/4*cos(direction), end[1]-.16*n/4*sin(direction), end[2]-.02*n
                        stage.mesh("Last birch leaves",[(x0,y0,z0),
                                   (x0+dx/2-dy/4,y0+dy/2+dx/4,z0-.024),
                                   (x0+dx,y0+dy,z0-.082),
                                   (x0+dx/2+dy/4,y0+dy/2-dx/4,z0-.027)],
                                   [(0,1,2,3)],rng.choice(leaves))


def entrance_set(stage, font, steel, rusty, cement, seam, faded, amber, paper, deep, teal):
    x, wall = 0, 4.55
    stage.box((x, wall - 0.08, 1.23), (1.37, 0.18, 2.47), seam)
    stage.box((x, wall - 0.19, 1.19), (1.15, 0.16, 2.31), teal)
    stage.box((x, wall - 0.28, 1.80), (0.86, 0.028, 0.22), deep)
    for dx in (-0.31, -0.16, 0, 0.16, 0.31):
        stage.box((x + dx, wall - 0.31, 1.80), (0.034, 0.040, 0.23), steel)
    stage.tube((0.36, wall - 0.32, 0.87), (0.36, wall - 0.32, 1.15),
               0.023, rusty)
    for y, z, size in ((3.98, 0.060, 1.16), (4.14, 0.14, 0.86), (4.30, 0.225, 0.59)):
        stage.box((0, y, z), (1.72, size, 0.13), cement)
    stage.box((x, wall - 0.51, 2.63), (2.11, 1.34, 0.21), cement)
    stage.box((x, wall - 1.16, 2.57), (2.11, 0.065, 0.115), steel)
    stage.oval((x, wall - 0.71, 2.49), (0.13, 0.11, 0.046), amber)
    stage.light("Amber bulb at entrance", "POINT", (x, wall - 0.90, 2.39),
                (0, wall, 1.1), "ffb574", 46, 0.26)
    stage.box((0.94, wall - 0.095, 1.92), (0.26, 0.032, 0.25), deep)
    stage.text("Entrance no. 3", "3", font, paper, (0.94, wall - 0.12, 1.92),
               0.14, size=0.16, wall=True)

    board_x = -1.52
    stage.box((board_x, 4.39, 1.54), (1.20, 0.145, 0.96), teal)
    stage.box((board_x, 4.307, 1.54), (1.08, 0.044, 0.86), deep)
    stage.box((board_x, 4.273, 1.82), (1.02, 0.022, 0.22), faded)
    stage.text("Board header", "ОБЪЯВЛЕНИЯ", font, deep, (board_x, 4.254, 1.82),
               0.82, size=0.132, wall=True)
    for index, (dx, h, tone) in enumerate(((-0.33, 0.34, paper),
                                           (-0.03, 0.42, faded), (0.30, 0.31, paper))):
        stage.box((board_x + dx, 4.272, 1.45), (0.25, 0.018, h), tone)
        for row in range(5):
            stage.box((board_x + dx - 0.018, 4.26, 1.51 - row * 0.035),
                      (0.155 + (index + row) % 3 * 0.029, 0.006, 0.013), seam)

    seat_x, seat_y = 1.63, 3.80
    for dx in (-0.71, 0.71):
        stage.box((seat_x + dx, seat_y, 0.25), (0.095, 0.48, 0.50), steel)
        stage.box((seat_x + dx, seat_y + 0.19, 0.65), (0.070, 0.075, 0.65), steel)
    for dy in (-0.15, 0, 0.15):
        stage.box((seat_x, seat_y + dy, 0.47), (1.83, 0.125, 0.068), rusty)
    for z in (0.66, 0.82):
        stage.box((seat_x, seat_y + 0.22, z), (1.83, 0.055, 0.115), rusty)
    stage.tube((2.79, 3.84, 0), (2.79, 3.84, 0.53), 0.19, teal,
               end_radius=0.23, sides=8)
    stage.tube((2.79, 3.84, 0.528), (2.79, 3.84, 0.545), 0.229, deep, sides=8)
    vovan(stage, (seat_x - 0.05, seat_y - 0.11, 0))


def courtyard(scene, font, title_colors):
    stage = Set(scene, "1999 / Двор и гаражи", offset=(64, 0, 0))
    rng = Random(1999)
    asphalt = material("Yard / gray asphalt", "4f5753", weather=21)
    damp = material("Yard / wet patch", "394b4b", weather=30, metal=0.93)
    wet_surface=damp.node_tree.nodes.get("Principled BSDF")
    wet_surface.inputs["Roughness"].default_value=0.09
    wet_surface.inputs["Coat Weight"].default_value=0.9
    soil = material("Yard / soil", "4d5240", weather=12)
    cement = material("Yard / faded concrete", "9c947a", weather=15)
    cement_shade = material("Yard / concrete joins", "655f51", weather=18)
    faded = material("Yard / bone trim", "c2b393", weather=18)
    iron = material("Yard / iron", "383f3b", weather=25, metal=0.22)
    rust = material("Yard / rust and old bench slats", "965a3e", weather=27)
    white = material("Yard / ivory glazing bead", "b6ad8d", weather=19)
    teal = material("Yard / blue-green doors", "405f57", weather=22)
    glass = material("Yard / cool windows", "536777", metal=0.22, glow=0.055)
    blue = material("Yard / dark windows", "313e47", glow=0.045)
    amber = material("Yard / amber glass", "ffbf73", glow=1.6)
    bulb = material("Yard / lamp capsule", "ffc17e", glow=5)
    lilac = material("Yard / metal garage", "625b69", weather=27)
    brick = material("Yard / terracotta garage", "855c4a", weather=30)
    paper = material("Yard / flyers", "decb9d")
    bark = material("Yard / trunk", "665748", weather=15)
    leaves = [material("Yard / leaves " + tone, tone, weather=6)
              for tone in ("a57543", "785037", "ae663f", "917146", "b48851")]

    stage.box((0, -4.4, -0.15), (48, 39, 0.26), asphalt)
    for x in (-4.0, 4.35):
        stage.box((x, -2.40, -0.015), (2.49, 12.65, 0.08), soil)
        for index in range(17):
            stage.box((x + (1.22 if x < 0 else -1.22), -8.43 + index * 0.749, 0.039),
                      (0.18, 0.73, 0.128), cement)
    for index in range(18):
        stage.box((-0.20 + rng.uniform(-0.034, 0.034), -8.34 + index * 0.704, 0.022),
                  (1.84, 0.682, 0.072), cement if index % 4 else faded)
    for index in range(13):
        stage.box((-4.5 + index * 0.71, 3.50, 0.026), (0.69, 1.16, 0.071), cement)
    for index in range(22):
        x, y = rng.uniform(-3.1, 3.0), rng.uniform(-10.0, 2.5)
        if abs(x + 0.2) > 1.04:
            stage.oval((x, y, 0.004), (rng.uniform(0.09, 0.57),
                                      rng.uniform(0.10, 0.35), 0.005), damp, sides=7)
    grate_x, grate_y = 1.19, -4.65
    stage.tube((grate_x, grate_y, -0.019), (grate_x, grate_y, 0.002),
               0.405, iron, sides=18)
    stage.tube((grate_x, grate_y, 0.002), (grate_x, grate_y, 0.011),
               0.356, rust, sides=18)
    stage.tube((grate_x, grate_y, 0.011), (grate_x, grate_y, 0.016),
               0.333, iron, sides=18)
    for j in range(-3, 4):
        for i in range(-3, 4):
            if i * i + j * j < 15:
                stage.box((grate_x + i * 0.075, grate_y + j * 0.075, 0.021),
                          (0.051, 0.023, 0.010), rust, yaw=0.45)
    palette = (cement, faded, cement_shade, white, glass, blue, amber, iron)
    for x, y, levels in ((0.0, 4.55, 5), (-13.3, 7.2, 5), (13.3, 8.5, 5),
                         (-8.1, 14.7, 6), (6.3, 16, 6)):
        facade(stage, x, y, levels, palette, rng, entrance=(x == 0))
    side=Set(scene,"Western street / side elevation",offset=(54,-0.8,0))
    side.root.rotation_euler.z=radians(90)
    for center in (-13.0,0,13.0):
        facade(side,center,0.0,5,palette,rng)
    side.finish()
    garages(stage, rng, cement_shade, iron, (teal, lilac, brick), iron, white, rust)
    for x, y, height in ((-3.23, -6.2, 3.85), (-4.16, -0.7, 4.35),
                         (-4.28, 2.51, 5.0), (-7.4, 4.7, 4.65), (6.88, 3.75, 3.6)):
        tree(stage, rng, x, y, height, bark, leaves)
    for x, y in ((-2.35, -1.4), (2.54, 2.47)):
        stage.tube((x, y, 0), (x, y, 3.82), 0.058, iron)
        stage.tube((x, y, 3.82), (x + 0.43, y, 4.01), 0.041, iron)
        stage.box((x + 0.49, y, 4.00), (0.32, 0.18, 0.09), iron)
        stage.box((x + 0.49, y, 3.95), (0.22, 0.12, 0.033), amber)

    hatchback(stage,font)
    utility_details(stage,font,iron,paper,rust,bulb)
    entrance_set(stage, font, iron, rust, cement, cement_shade, faded, bulb, paper, blue, teal)
    garage_piece(stage)
    sky(stage)
    snow_cover(stage)
    flurries(stage)
    yard_dog(stage)
    bench_cat(stage)
    flight(stage)
    stage.light("Storeroom sun", "SUN", (-7,-8,7.5), (0,1,1), "ffc084", 1.32, radians(9))
    stage.light("November sun", "SUN", (11,1.76,3.96), (0,0,0),
                "ffd0a2", 2.25, radians(3))
    for name, before, after in (("Storeroom sun",1.32,0),("November sun",0,2.25)):
        light = stage.collection.objects[name].data
        for frame, energy in ((450,before),(451,after)):
            light.energy = energy
            light.keyframe_insert(data_path="energy", frame=frame)
    stage.light("Blue courtyard fill", "AREA", (5, -5, 8), (0, 3, 2),
                "b4cafa", 1050, 11.0)
    stage.light("Face and lap fill", "AREA", (2.9, 0.23, 2.35), (1.65, 3.73, 1.08),
                "ffd0a0", 92, 2.25)
    stage.camera("07 / Вынырнуть",31,(
        (451,(0.31,-8.94,2.40),(0.55,0.4,1.54)),
        (513,(1.61,-7.02,1.42),(-0.80,-3.0,1.06))))
    stage.camera("08 / Девятка",29,(
        (514,(-0.17,-8.51,1.10),(-1.79,-4.45,0.73)),
        (604,(0.81,-8.18,1.38),(-1.80,-4.26,0.71))))
    stage.camera("09 / Гаражный ряд",34,(
        (605,(-.60,2.86,.79),(2.07,.55,.63)),
        (659,(-.65,2.83,.74),(1.04,.44,.56))))
    stage.camera("09b / Эхо на кирпиче",14,(
        (660,(4.64,4.39,1.31),(4.96,2.54,1.23)),
        (701,(5.17,4.39,1.38),(5.04,2.54,1.24))))
    stage.camera("10 / Под кронами",29,(
        (702,(0.18,1.23,1.02),(-4.08,-0.63,1.90)),
        (733,(-0.50,1.75,1.33),(-4.16,-0.60,2.04))))
    stage.camera("10b / Стая в контровом свете",32,(
        (734,(-.41,-.62,1.62),(3.25,-.58,3.26)),
        (789,(-.52,-.27,1.88),(3.59,1.25,3.92))))
    stage.camera("11 / Подъезд",30,(
        (790,(1.48,-4.76,2.04),(-0.39,4.28,2.49)),
        (888,(0.04,-1.28,1.70),(-0.73,4.31,1.76))))
    stage.camera("12 / Газета двора",38,(
        (889,(-0.65,1.04,1.74),(-1.50,4.29,1.52)),
        (982,(-1.55,1.38,1.58),(-1.52,4.30,1.48))))
    ink,plate,accent=title_colors
    panel=stage.pivot("Board / sliding enamel label",(-1.52,4.24,1.07))
    stage.box((0,0,0),(1.16,0.042,0.24),plate,parent=panel)
    for i,body in enumerate(("СЛОТ РЕКЛАМЫ:","ДОСКА У ПОДЪЕЗДА")):
        stage.text(body,body,font,accent if i==0 else ink,(0,-0.025,0.056-i*0.109),
                   1.08,size=0.092,depth=0.001,parent=panel,wall=True)
    for frame,scale,z in ((887,0.001,1.21),(904,1,1.03),(972,1,1.03),(983,0.001,1.21)):
        panel.scale=(scale,)*3
        panel.location.z=z
        for channel in ("location","scale"):
            panel.keyframe_insert(data_path=channel,frame=frame)
    stage.camera("13 / За козырьком",40,(
        (983,(-0.97,0.31,1.58),(-0.43,4.35,2)),
        (1050,(-0.45,0.54,1.47),(1.51,3.65,1.09))))
    player=stage.camera("14 / Вован",46,(
        (1051,(1.24,0.78,1.48),(1.58,3.52,0.98)),
        (1150,(1.65,1.19,1.54),(1.61,3.52,1.00))))
    stage.title(player,("1999 //","ЭПОХА БАТИ ВОВАНА"),font,*title_colors,show=1066,hide=1135)
    stage.camera("15 / Бой",43,(
        (1151,(1.37,2.13,1.10),(1.58,3.31,0.96)),
        (1240,(1.51,2.04,1.43),(1.67,3.32,1.00))))
    stage.camera("16 / Аккорд",44,(
        (1241,(2.35,1.97,1.37),(1.79,3.32,1.16)),
        (1325,(2.32,1.83,1.42),(1.64,3.48,1.29))))
    stage.camera("17a / Слушательница",45,(
        (1326,(2.97,2.58,1.04),(2.23,3.74,.81)),
        (1370,(2.80,2.48,1.02),(2.24,3.74,.81))))
    stage.camera("17 / Лавка",38,(
        (1371,(0.17,1.16,1.18),(1.59,3.55,0.95)),
        (1405,(0.71,-0.24,1.82),(1.43,3.69,1.08))))
    stage.camera("18 / Над крышами",33,(
        (1406,(0.76,-0.36,1.87),(1.41,3.78,1.11)),
        (1500,(-4.2,-16.8,13.2),(0.81,3.62,3.86))))
    stage.finish()
