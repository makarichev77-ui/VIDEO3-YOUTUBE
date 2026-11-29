"""Faceted facial features and a keyable speech-open control on each head."""
from ep01_geometry import material


def face(stage,name,head,skin,cheek,hair,dark):
    eye_white=material(name+" / sclera","eee4cc")
    iris=material(name+" / iris","59594a" if name=="Серёга" else "474638")
    lips=material(name+" / lip","a76559" if name=="Димон" else "a7634b")
    inside=material(name+" / mouth interior","492e31")
    s=1 if name=="Димон" else -1
    for side in (-1,1):
        x=side*0.065
        # Slightly hooded almond eye; upper rim follows the eyebrow.
        eye=stage.pivot("Blink", (x,-0.117,0.011), head)
        start=1060 if name=="Молодой Вован" else (72 if name=="Димон" else 123)
        for f in range(start,1500 if start>1000 else 450,113):
            for step,height in ((0,1),(3,0.08),(7,1)):
                eye.scale.z=height
                eye.keyframe_insert(data_path="scale",frame=f+step)
        stage.oval((0,0,0),(0.031,0.010,0.012),eye_white,
                   sides=10,parent=eye,name="Sclera")
        stage.oval((s*0.004,-0.009,-0.001),(0.012,0.003,0.0105),iris,parent=eye)
        stage.oval((s*0.004,-0.012,-0.001),(0.006,0.002,0.008),dark,parent=eye)
        stage.oval((s*0.004-0.003,-0.014,0.003),(0.002,0.001,0.002),eye_white,parent=eye)
        stage.tube((x-side*0.030,-0.123,0.035),(x+side*0.024,-0.112,0.034+0.003*side),
                   0.007,hair,end_radius=0.004,parent=head)
        stage.oval((side*0.148,-0.001,-0.019),(0.022,0.030,0.044),skin,parent=head)
        stage.oval((side*0.160,-0.018,-0.018),(0.010,0.013,0.023),cheek,parent=head)

    stage.loft("Bridge and tip",[(0,-0.130,-0.053,0.025,0.011),
                                 (0,-0.140,-0.040,0.028,0.020),
                                 (0,-0.128,-0.022,0.016,0.014),
                                 (0,-0.114,0.029,0.012,0.007)],skin,sides=7,parent=head)
    for side in (-1,1):
        stage.oval((side*0.022,-0.132,-0.047),(0.012,0.012,0.008),cheek,parent=head)
    head["speech_open"]=0.0
    head.id_properties_ui("speech_open").update(min=0.0,max=1.0,
        description="Jaw opening. Key from closed (0) to fully open (1) for dialogue.")
    jaw=next(o for o in head.children if o.name==name+" face")
    jaw.shape_key_add(name="Rest")
    open_jaw=jaw.shape_key_add(name="Lower jaw")
    for point in open_jaw.data:
        weight=max(0,min(1,(-point.co.z-0.065)/0.082))
        point.co.z-=0.018*weight
        point.co.y+=0.005*weight
    jaw_driver=open_jaw.driver_add("value").driver
    jaw_driver.type="AVERAGE"
    target=jaw_driver.variables.new().targets[0]
    target.id=head
    target.data_path='["speech_open"]'
    width=0.053 if name=="Молодой Вован" else 0.049
    def shape(label,points,opened,mat):
        obj=stage.mesh(label,points,[tuple(range(len(points)))],mat,head)
        obj.shape_key_add(name="Rest")
        key=obj.shape_key_add(name="Open")
        for point,co in zip(key.data,opened):
            point.co=co
        driver=key.driver_add("value").driver
        driver.type="AVERAGE"
        v=driver.variables.new()
        v.name="opening"
        v.targets[0].id=head
        v.targets[0].data_path='["speech_open"]'
    def strip(label,halfwidth,bands,open_bands,depth,mat):
        def outline(bounds):
            vertices=[]
            for h,indices in ((bounds[0],range(9)),(bounds[1],range(8,-1,-1))):
                for i in indices:
                    t=(i-4)/4
                    taper=0.04+0.96*(1-t*t)
                    vertices.append((t*halfwidth,-0.129+0.010*t*t-depth,
                                     -0.084+0.003*s*t+h*taper))
            return vertices
        shape(label,outline(bands),outline(open_bands),mat)
    strip("Oral cavity",width,(-0.001,0.001),(-0.035,0.011),0,inside)
    strip("Upper incisors",width*0.76,(0.0003,0.0004),(0.002,0.008),0.001,eye_white)
    strip("Upper lip",width,(0.001,0.007),(0.011,0.016),0.002,lips)
    strip("Lower lip",width,(-0.008,-0.001),(-0.041,-0.035),0.0025,lips)
    # A silent performance with pauses. The dialogue pass can replace these keys.
    if name!="Молодой Вован":
        beats=((74,0),(93,0.34),(102,0.06),(111,0.51),(122,0),(155,0),
               (175,0.47),(187,0.10),(201,0.57),(210,0),(225,0.24),(235,0)) if name=="Димон" else (
               (264,0),(279,0.35),(289,0.03),(300,0.42),(311,0),(331,0.19),
               (342,0.50),(351,0.05),(362,0.37),(376,0))
        for frame,value in beats:
            head["speech_open"]=value
            head.keyframe_insert(data_path='["speech_open"]',frame=frame)

    # Individual angular hairline, temples and a longer nape on the musician.
    if name!="Димон":
        locks=((-0.074,0.042,0.063),(-0.019,0.053,0.052),(0.047,0.043,0.068),
               (0.097,0.026,0.081)) if name=="Серёга" else (
               (-0.088,0.034,0.055),(-0.036,0.046,0.043),(0.040,0.043,0.058),
               (0.092,0.032,0.065))
        for x,w,bottom in locks:
            sweep=0.019 if name=="Серёга" or x<0 else -0.020
            verts=[(x-w,-0.104,0.120),(x+w,-0.104,0.120),
                   (x+w*0.63+sweep,-0.119,bottom+0.009),(x-w*0.64+sweep,-0.122,bottom)]
            stage.mesh("Combed fringe",verts,[(3,2,1,0)],hair,head)
        for side in (-1,1):
            stage.oval((side*0.134,0.002,0.038),(0.023,0.066,0.050),hair,parent=head)
        if name=="Молодой Вован":
            stage.oval((0,0.077,0.014),(0.137,0.072,0.11),hair,parent=head)
