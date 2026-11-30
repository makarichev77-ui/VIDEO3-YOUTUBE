"""Open window bays and animated flats in the courtyard entrance block."""
from math import radians

from ep01_geometry import material, rgb


from ep01_speech import animate_speech


def switched_room(label, events):
    wall = material("Flat / " + label, "353d4a")
    shader = wall.node_tree.nodes.get("Principled BSDF")
    emit = shader.inputs["Emission Strength"]
    color = shader.inputs["Base Color"]
    shader.inputs["Emission Color"].default_value = (*rgb("ffad63"), 1)
    for frame, on in events:
        color.default_value = (*rgb("d99868" if on else "353d4a"), 1)
        emit.default_value = 1.12 if on else .025
        for socket in (color, emit):
            socket.keyframe_insert(data_path="default_value", frame=frame)
    return wall


def resident(stage, x, front, z):
    skin = material("Neighbour / warm complexion", "c79679")
    hair = material("Neighbour / silver hair", "a7a195")
    cardigan = material("Neighbour / plum cardigan", "704653", weather=25)
    collar = material("Neighbour / scarf", "c0a98a")
    dark = material("Neighbour / spectacles", "3c3034")
    body = stage.pivot("Соседка у окна", (x+.19,front+.28,z-.53))
    stage.loft("Cardigan",[(0,.06,-.19,.17,.13),(0,.06,.18,.20,.13),
               (0,.025,.34,.236,.131),(0,0,.399,.10,.079)],cardigan,parent=body)
    stage.oval((0,-.017,.394),(.107,.091,.080),collar,parent=body)
    head = stage.pivot("Neighbour / looking down", (0,0,.424),body)
    stage.oval((0,-.019,.105),(.114,.101,.146),skin,sides=12,parent=head)
    stage.oval((0,.002,.170),(.123,.10,.103),hair,sides=12,parent=head)
    stage.oval((0,.087,.169),(.068,.062,.070),hair,parent=head)
    stage.oval((0,-.115,.106),(.026,.031,.043),skin,parent=head)
    for sign in (-1,1):
        ax = sign*.051
        stage.oval((ax,-.111,.133),(.013,.007,.009),dark,parent=head)
        for a,b in [((-.035,.019),(.032,.019)),((.032,.019),(.026,-.020)),
                    ((.026,-.020),(-.027,-.020)),((-.027,-.020),(-.035,.019))]:
            stage.tube((ax+a[0],-.115,.134+a[1]),(ax+b[0],-.115,.134+b[1]),.0038,dark,parent=head)
        stage.tube((sign*.185,.026,.305),(sign*.212,-.067,.136),.065,cardigan,parent=body)
        stage.tube((sign*.212,-.067,.136),(sign*.151,-.183,.065),.053,cardigan,parent=body)
        stage.oval((sign*.14,-.194,.059),(.052,.053,.026),skin,parent=body)
    stage.tube((-.017,-.114,.143),(.017,-.114,.143),.004,dark,parent=head)
    mouth=stage.pivot("Neighbour / lips",(0,-.117,.044),head)
    stage.oval((0,0,0),(.022,.004,.012),dark,parent=mouth)
    rose=material("Neighbour / lip tint","9c625b")
    stage.oval((0,-.002,.013),(.022,.0025,.002),rose,parent=mouth)
    stage.oval((0,-.002,-.012),(.020,.0025,.0025),rose,parent=mouth)
    head["speech_open"]=0.0
    animate_speech(head,"neighbor")
    driver=mouth.driver_add("scale",2).driver
    var=driver.variables.new()
    var.name="opening"
    var.targets[0].id=head
    var.targets[0].data_path='["speech_open"]'
    driver.expression=f"{mouth.scale.z}*(.18+.95*opening)"
    for frame, y, lean, turn in ((451,.45,1,-28),(985,.45,1,-28),(1008,.27,7,-13),
                                 (1035,.25,12,8),(1050,.25,12,12),(1460,.29,7,8)):
        body.location.y = front+y
        body.keyframe_insert(data_path="location",frame=frame)
        head.rotation_euler = (radians(lean),0,radians(turn))
        head.keyframe_insert(data_path="rotation_euler",frame=frame)


def entrance_block(stage, front, palette, rng):
    concrete, trim, seam, white, glass, shade, amber, steel = palette
    depth, width, story, floors = 7.40, 12.8, 2.54, 5
    height = story*floors
    side = width/2
    ochre = material("Flat / drawn linen", "b79a73")
    curtain = material("Neighbour / blue curtains", "53717a", weather=18)
    roof = material("House / tar roof", "4e5157", weather=18)
    gable = material("House / ochre end panels", "a08f78", weather=12)
    kitchen = [(1,False),(992,False),(994,True),(1475,True),(1477,False)]
    rooms = {
        (1,4): switched_room("neighbour", kitchen),
        (1,2): switched_room("kitchen", [(1,True),(814,True),(816,False),(1451,False),(1453,True)]),
        (1,3): switched_room("landing", [(1,False),(843,False),(845,True)]),
        (2,5): switched_room("east bedroom", [(1,False),(1479,False),(1481,True)]),
    }
    stage.box((0,front+depth-.12,height/2),(width,.24,height),concrete)
    stage.box((0,front+depth/2,height+.045),(width+.16,depth+.16,.12),roof)
    for x in (-side,side):
        stage.box((x,front+depth/2,height+.18),(.19,depth+.22,.26),trim)
    for y in (front,front+depth):
        stage.box((0,y,height+.18),(width,.18,.26),trim)
    for px,py in ((-4.7,2.1),(1.8,4.2),(4.1,2.8)):
        stage.box((px,front+py,height+.35),(.60,.72,.68),gable)
        stage.box((px,front+py,height+.72),(.76,.87,.09),steel)
    for sign in (-1,1):
        edge = sign*(side-.12)
        for level in range(floors):
            base=level*story
            for y in (1.26,3.7,6.14):
                wy=front+y
                stage.box((edge,wy,base+.56),(.24,2.44,1.12),gable)
                stage.box((edge,wy,base+2.39),(.24,2.44,.30),gable)
                for offset in (-.88,.88):
                    stage.box((edge,wy+offset,base+1.68),(.24,.68,1.12),gable)
                stage.box((edge-sign*.16,wy,base+1.68),(.05,1.08,1.12),glass if level%3 else shade)
                stage.box((edge+sign*.02,wy,base+1.68),(.12,.052,1.12),white)
                stage.box((edge+sign*.10,wy,base+1.105),(.36,1.22,.080),trim)
            stage.box((edge+sign*.12,front+depth/2,base+.07),(.03,depth,.046),seam)
    for level in range(floors):
        base = level*story
        stage.box((0,front+depth/2,base+.015),(width,depth,.13),seam)
        for col in range(7):
            x = (col-3)*1.77
            left = -side if col==0 else x-.885
            right = side if col==6 else x+.885
            w = .74 if col==3 else 1.22
            z = base+1.68
            if level==0 and col in (2,3):
                stage.box(((left+right)/2,front+.13,base+story/2),
                          (right-left,.26,story),concrete)
                continue
            low, high = z-.57,z+.57
            for xa,xb,za,zb in ((left,right,base,low),(left,right,high,base+story),
                                 (left,x-w/2,low,high),(x+w/2,right,low,high)):
                stage.box(((xa+xb)/2,front+.17,(za+zb)/2),(xb-xa,.34,zb-za),concrete)
            hero = (level,col)==(1,4)
            wall = rooms.get((level,col)) or rng.choices((glass,shade,amber),weights=(5,4,2))[0]
            stage.box((x,front+.98,z),(w+.46,.08,1.56),wall)
            for sign in (-1,1):
                stage.box((x+sign*(w/2+.10),front+.67,z),(.13,.66,1.46),seam)
                stage.box((x+sign*(w/2-.029),front+.065,z),(.058,.105,1.14),white)
                if hero or (col+level)%3==0:
                    for fold in range(3):
                        stage.box((x+sign*(w/2-.047-fold*.038),front+.20+.022*(fold%2),z+.06),
                                  (.045,.055,1.01),curtain if hero else ochre)
            for dz in (-.55,.55):
                stage.box((x,front+.065,z+dz),(w,.11,.054),white)
            stage.box((x+(-.21 if hero else .07)*w,front+.065,z),(.043,.11,1.12),white)
            stage.box((x,front-.016,low-.01),(w+.15,.46,.078),trim)
            if hero:
                stage.box((x,front+.52,low-.018),(w+.22,.78,.08),trim)
                resident(stage,x,front,z)
                stage.light("Neighbour kitchen practical","POINT",(x+.35,front+.35,z+.46),
                            (x,front,z),"ffc084",0,.19)
                lamp=stage.collection.objects["Neighbour kitchen practical"].data
                for f,on in kitchen:
                    lamp.energy=19 if on else 0
                    lamp.keyframe_insert(data_path="energy",frame=f)
            if level and col in (1,5):
                stage.box((x,front-.56,low-.05),(1.62,1.20,.135),seam)
                for offset in (-.75,.75):
                    stage.box((x+offset,front-.57,low+.30),(.072,1.10,.62),trim)
                    stage.box((x+offset,front-.57,low+.50),(.052,1.12,.055),steel)
                stage.box((x,front-1.10,low+.24),(1.56,.072,.48),trim)
                for bar in range(8):
                    stage.box((x-.70+bar*.20,front-1.09,low+.54),(.021,.032,.16),steel)
                stage.box((x,front-1.10,low+.64),(1.61,.070,.05),steel)
        stage.box((0,front-.012,base+.07),(width,.028,.028),seam)
    for x in (-side+.13,side-.13):
        stage.tube((x,front-.12,.28),(x,front-.12,height+.13),.067,steel)
        for level in range(floors):
            stage.box((x,front-.08,level*story+.60),(.17,.23,.046),trim)
