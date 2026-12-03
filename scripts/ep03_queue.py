"""An individual silhouette and a small piece of business for people in the line."""
from math import sin,cos
from mathutils import Matrix
from ep01_geometry import material


def dress_queue(s,actor,index):
    skull=next(o for o in actor.head.children if o.name.endswith(" skull"))
    if index in (0,2):
        ink=material(actor.name+" / пряди","30262a" if index==0 else "42302b")
        for j in range(7):
            a=-.75+j*.24
            pts=[]
            for theta,r,d,z in ((a+.42,.140,.127,.148),(a+.29,.158,.142,.103),
                                  (a+.09,.157,.139,.083),(a-.05,.146,.136,.047+.009*cos(j))):
                pts.append((r*sin(theta),.009-d*cos(theta),z))
            verts=[]
            for k,(x,y,z) in enumerate(pts):
                w=(.012,.025,.018,.0007)[k]
                verts.extend(((x-w,y,z),(x,y-.004,z+.003),(x+w,y,z)))
            obj=s.mesh("Зачёсанная прядь",verts,[(k,k+1,k+4,k+3) for k in (0,1,3,4,6,7)],ink,skull)
            for poly in obj.data.polygons:poly.use_smooth=True
    if index in (4,6,7):
        fabric=material(actor.name+" / пальто",("685361" if index==4 else "50647c" if index==6 else "876343"),weather=12)
        coat=s.loft("Зимнее пальто",[(0,.018,z,rx,ry) for z,rx,ry in
            ((.65,.255,.197),(.695,.256,.196),(.84,.24,.186),(1.05,.221,.162),
             (1.255,.232,.17),(1.36,.254,.174),(1.414,.230,.149),(1.46,.125,.116))],
             fabric,sides=28,parent=actor.obj)
        for poly in coat.data.polygons:poly.use_smooth=True
        for key in ("hips","spine"):
            group=coat.vertex_groups.new(name=key)
            for vertex in coat.data.vertices:
                w=max(0,min(1,(vertex.co.z-.93)/.32))
                group.add([vertex.index],w if key=="spine" else 1-w,"REPLACE")
        mod=coat.modifiers.new("Пальто следует корпусу","ARMATURE")
        mod.object=actor.obj
        mod.use_deform_preserve_volume=True
        for z,y in ((1.38,-.161),(1.29,-.168)):
            for sign in (-1,1):
                s.oval((sign*.074,y,z),(.012,.008,.012),fabric,sides=12,parent=actor.head.parent)
    if index==4:
        wool=material("Зинин платок","813f54")
        s.loft("Платок / макушка",[(0,.02,.055,.17,.155),(.005,.021,.131,.16,.15),
                                  (.011,.025,.193,.085,.081)],wool,sides=28,parent=skull)
        for side in (-1,1):
            s.mesh("Завязки платка",[(side*.155,-.024,.10),(side*.154,.11,.057),
                   (side*.091,.035,-.173),(side*.085,-.073,-.147)],[(0,1,2,3)],wool,skull)
    if index in (4,6):
        bone=actor.obj.data.bones["hand-1"]
        anchor=s.pivot("Ручная кладь",(0,0,0),actor.obj)
        anchor.parent_type="BONE"
        anchor.parent_bone=bone.name
        anchor.matrix_parent_inverse=(bone.matrix_local@Matrix.Translation((0,bone.length,0))).inverted()
        x,y,z=bone.tail_local
        canvas=material(actor.name+" / сумка","845b3c" if index==6 else "577269",weather=9)
        binding=material(actor.name+" / кант сумки","cfb081")
        path=[(x,y-.027,z+.003),(x-.079,y-.035,z-.072),(x-.086,y-.032,z-.116)]
        for sign in (-1,1):
            pts=[(x+sign*(xx-x),yy,zz) for xx,yy,zz in path]
            for a,b in zip(pts,pts[1:]):s.tube(a,b,.009,binding,parent=anchor)
        s.loft("Сумка / полотно",[(x,y,z-.382,.149,.061),(x,y,z-.345,.164,.073),
               (x,y,z-.14,.152,.069),(x,y,z-.113,.122,.056)],canvas,sides=12,parent=anchor)
        for k in range(3):
            s.box((x,y-.066,z-.22+k*.025),(.237,.008,.008),binding,parent=anchor)
    if index in (0,1,2,3):
        for eye in [o for o in skull.children_recursive if o.name.startswith("Gaze")]:
            for frame,shift in ((135,.001),(295,.004),(520,-.002),(678,.002),(970,-.004),(1260,.004),(1485,-.003),(1599,.001)):
                eye.location.x=shift
                eye.keyframe_insert(data_path="location",frame=frame)
