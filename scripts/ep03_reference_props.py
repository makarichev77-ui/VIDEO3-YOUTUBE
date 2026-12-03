"""Photo-mapped sheet metal, glazing and rye crust for the 1999 shop."""
from math import cos, sin, tau
from pathlib import Path
from random import Random

import bpy
from ep01_geometry import material

PHOTOS = Path(__file__).resolve().parents[1] / "assets/ep03/inserts"
KIOSK = "Weathered_kiosk_in_winter_twilight_ecbb74e5_2K.jpg"
BREAD = "Holding_rye_bread_in_mittens_b69ad04d_2K.jpg"


def photo_material(name, filename, glow=0):
    mat = material(name, "ae967c")
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    pic = nodes.new("ShaderNodeTexImage")
    pic.image = bpy.data.images.load(str(PHOTOS / filename), check_existing=True)
    bsdf = nodes.get("Principled BSDF")
    links.new(pic.outputs["Color"], bsdf.inputs["Base Color"])
    if glow:
        links.new(pic.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = glow
    return mat


def photo_panel(s, name, verts, pixels, mat):
    """Four matched corners, clockwise from upper left in the source photograph."""
    obj = s.mesh(name, verts, [(3, 2, 1, 0)], mat, s.root)
    uv = obj.data.uv_layers.new(name="Reference")
    for loop in obj.data.loops:
        x, y = pixels[loop.vertex_index]
        uv.data[loop.index].uv = (x / 1143, 1 - y / 2048)
    return obj


def shop_skin(s):
    ink = photo_material("Фотоэмаль, ржавчина и вывеска", KIOSK, .28)
    window = photo_material("Янтарные витрины Лакомки", KIOSK, .94)
    iron = material("Тёмная оконная замазка", "343e45", metal=.3)
    zinc = material("Потёртый металл рамы", "898579", metal=.38)
    snow = material("Снежная шапка и сосульки", "e1e9ed")
    def front(name, left, right, y, low, high, uv, mat=ink):
        photo_panel(s, name, [(left,y,high),(right,y,high),(right,y,low),(left,y,low)], uv, mat)

    front("Реклама сухариков, оригинальная эмаль", -1.92,1.92,.673,2.29,3.10,
          [(413,690),(953,750),(950,897),(417,870)])
    for z in (2.275,3.114):
        s.box((0,.681,z),(3.92,.075,.033),iron)
    for x in (-1.946,1.946):
        s.box((x,.68,2.70),(.039,.08,.855),iron)
    front("Панели со сколами под прилавком", -1.90,1.90,.805,.10,1.035,
          [(431,1235),(885,1220),(882,1449),(429,1501)])
    for x in (-1.52,1.52):
        front("Боковая стойка витрины", x-.38,x+.38,.792,1.055,2.275,
              [(156,943),(261,926),(269,1374),(163,1402)])
    for side in (-1,1):
        x=side*1.927
        photo_panel(s,"Боковина с облупленной синей краской",
                   [(x,3.22,2.95),(x,.715,3.09),(x,.715,.10),(x,3.22,.10)],
                   [(87,870),(395,699),(395,1483),(134,1405)],ink)
    # Recessed, illuminated displays stand behind the frames and open service hatch.
    front("Товары слева", -1.42,-.22,.858,1.079,2.236,
          [(432,953),(593,946),(593,1206),(431,1219)],window)
    front("Товары справа",.27,1.43,.858,1.079,2.236,
          [(727,951),(879,955),(878,1199),(729,1208)],window)
    front("Товары за окошком",-.24,.28,1.415,1.07,2.238,
          [(600,950),(715,951),(712,1207),(601,1210)],window)
    for x in (-1.43,-.83,-.232,.276,.83,1.435):
        s.box((x,.834,1.657),(.023,.037,1.17),zinc)
    for z in (1.085,1.666,2.236):
        s.box((0,.823,z),(2.90,.042,.026),iron)
    s.box((0,1.91,3.139),(4.02,2.58,.090),snow)
    rng=Random(513)
    for side in (-1,1):
        for j in range(24):
            y=.68+j*.106
            z=3.10+rng.uniform(-.018,.012)
            s.oval((side*1.978,y,z),(.040,.108,.043),snow,sides=12)
            if j%3!=1:
                s.tube((side*1.978,y,z),(side*1.978+.004,y,z-rng.uniform(.09,.29)),
                       rng.uniform(.011,.026),snow,end_radius=.0015)
    for j in range(30):
        x=-1.945+j*.134
        s.oval((x,.634,3.133+rng.uniform(-.012,.013)),(.118,.054,.043),snow,sides=12)
    # Short, sagging cables provide another depth cue above the stall.
    for i in range(3):
        points=[(-9+20*t/20,4.8+i*.31+.9*t/20,
                 5.2+i*.18+.72*(t/20)-.56*sin(3.14159*t/20)) for t in range(21)]
        for a,b in zip(points,points[1:]):
            s.tube(a,b,.012,iron,sides=5)


def rye_material(inside):
    name = "Пористый ржаной мякиш" if inside else "Подовая корка / тёмная рожь"
    mat = photo_material(name, BREAD)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    pic = next(n for n in nodes if n.type == "TEX_IMAGE")
    bsdf = nodes.get("Principled BSDF")
    axes = nodes.new("ShaderNodeSeparateXYZ")
    links.new(nodes.new("ShaderNodeTexCoord").outputs["Object"], axes.inputs[0])
    uv = nodes.new("ShaderNodeCombineXYZ")
    # Sample actual bread within the photograph. Coordinates follow the local loaf
    # through the pass, lift and split, including the newly exposed cut surface.
    for index,(axis,scale,origin) in enumerate((
        ("Y" if inside else "X", .60 if inside else .29, .544 if inside else .411),
        ("Z", .64 if inside else .42, .525 if inside else .501))):
        op=nodes.new("ShaderNodeMath")
        op.operation="MULTIPLY_ADD"
        component=axes.outputs[axis]
        if index==1 and not inside:
            # Wrap over the crown; a flat XZ projection streaks on top.
            bend=nodes.new("ShaderNodeMath")
            bend.operation="MULTIPLY_ADD"
            links.new(axes.outputs["Y"],bend.inputs[0])
            bend.inputs[1].default_value=.82
            links.new(axes.outputs["Z"],bend.inputs[2])
            component=bend.outputs[0]
        links.new(component,op.inputs[0])
        op.inputs[1].default_value=scale
        op.inputs[2].default_value=origin
        links.new(op.outputs[0],uv.inputs[index])
    links.new(uv.outputs[0],pic.inputs["Vector"])
    tone=nodes.new("ShaderNodeHueSaturation")
    tone.inputs["Value"].default_value=1.42 if inside else .81
    tone.inputs["Saturation"].default_value=.82
    links.new(pic.outputs["Color"],tone.inputs["Color"])
    gamma=nodes.new("ShaderNodeGamma")
    gamma.inputs["Gamma"].default_value=.73 if inside else .91
    links.new(tone.outputs[0],gamma.inputs["Color"])
    links.new(gamma.outputs[0],bsdf.inputs["Base Color"])
    bump=nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value=.51
    bump.inputs["Distance"].default_value=.0014 if inside else .0021
    links.new(pic.outputs["Color"],bump.inputs["Height"])
    links.new(bump.outputs[0],bsdf.inputs["Normal"])
    return mat


def rye_loaf(s, parent):
    rings=((-0.065,.118,.059),(-.060,.147,.072),(-.042,.157,.077),(-.014,.166,.081),
           (.021,.164,.081),(.047,.154,.075),(.070,.132,.066),(.084,.102,.049),(.090,.055,.026))
    def contour(v):
        x,y,z=v
        # A tin-baked section has straighter flanks than a baguette.
        sx=1 if x>=0 else -1
        sy=1 if y>=0 else -1
        h=max(0,(z+.062)/.155)
        return (sx*.167*(abs(x)/.167)**.81,y+sy*.0035*cos(x*28)*h,
                z+.0028*h*(sin(79*x+8*y)+cos(87*y+11*x)))
    shell=s.loft("Низ и корочка",[(0,0,z,rx,ry) for z,rx,ry in rings],
                 rye_material(False),sides=58,parent=parent,transform=contour)
    for poly in shell.data.polygons:
        poly.use_smooth=True
    # Folded paper around the base, like the bakery paper in the reference.
    # Both low flaps stay below the wrists. The existing split also separates the sleeve.
    paper=material("Пергамент булочной","b28353",weather=64)
    light=material("Заломы на пергаменте","c69b69",weather=48)
    rng=Random(87)
    count=30
    vertices=[]
    for i in range(count):
        a=tau*i/count
        h=rng.uniform(-.014,.016)+.012*cos(3*a+.4)
        width=rng.uniform(.98,1.035)
        for rx,ry,z in ((.138,.076,-.0645),(.171,.086,-.043),(.181,.095,-.011+h),
                        (.185*width,.098*width,-.005+h)):
            vertices.append((rx*cos(a),ry*sin(a),z))
    faces=[]
    for i in range(count):
        nxt=(i+1)%count
        for row in range(3):
            a,b=i*4+row,nxt*4+row
            faces.extend(((a,b,b+1),(a,b+1,a+1)))
    faces.append(tuple(reversed(range(0,count*4,4))))
    wrap=s.mesh("Крафтовая бумага с мятыми уголками",vertices,faces,paper,parent)
    wrap.data.materials.append(light)
    for poly in wrap.data.polygons:
        if poly.index%19 in (2,3,7):
            poly.material_index=1
