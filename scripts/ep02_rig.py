"""A deform skeleton with weighted fabric rings and foot-shaped shoes."""
from math import cos, sin, tau
import bpy
from mathutils import Vector, Quaternion, Matrix
from ep01_geometry import material
from ep01_faces import face

V=Vector
Z=V((0,0,1))
HIP=V((0,0,.92))
CHEST=V((0,0,1.43))


class Performer:
    def __init__(self, stage, name, at, yaw, colors, hat=False):
        self.stage=stage
        self.name=name
        self.origin=V(at)
        self.yaw=Quaternion(Z,yaw)
        skin,cheek,hair,jacket,trim,pants=[material(name+" / "+label,col) for label,col in
            zip(("skin","cheek","hair","jacket","trim","pants"),colors)]
        self.obj=stage.object(name+" / skeleton",bpy.data.armatures.new(name),stage.root)
        self.obj.location=at
        self.obj.rotation_euler.z=yaw
        bpy.context.view_layer.objects.active=self.obj
        self.obj.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        self.parents={}
        def bone(key,a,b,parent=None):
            bone=self.obj.data.edit_bones.new(key)
            bone.head=a
            bone.tail=b
            if parent:
                bone.parent=self.obj.data.edit_bones[parent]
                bone.use_connect=(bone.parent.tail-bone.head).length<.0001
            self.parents[key]=parent
        bone("hips",HIP,(0,0,1.08))
        bone("spine",(0,0,1.08),CHEST,"hips")
        for side in (-1,1):
            tag=str(side)
            hip=(side*.118,0,.92)
            knee=(side*.139,-.047,.486)
            ankle=(side*.148,.011,.094)
            shoulder=(side*.202,0,1.407)
            elbow=(side*.278,.008,1.119)
            wrist=(side*.291,-.045,.852)
            bone("socket"+tag,HIP,hip,"hips")
            bone("thigh"+tag,hip,knee,"socket"+tag)
            bone("shin"+tag,knee,ankle,"thigh"+tag)
            bone("foot"+tag,ankle,(ankle[0],-.189,.064),"shin"+tag)
            bone("upper"+tag,shoulder,elbow,"spine")
            bone("fore"+tag,elbow,wrist,"upper"+tag)
            bone("hand"+tag,wrist,(side*.29,-.06,.754),"fore"+tag)
        bpy.ops.object.mode_set(mode="OBJECT")
        self.rest={b.name:(b.head_local.copy(),b.tail_local.copy(),b.matrix_local.to_quaternion()) for b in self.obj.data.bones}
        self.previous={}
        self.rots={}
        self.objs=[]
        def skinmesh(label,rings,mat,segments=16):
            verts=[]; polys=[]; weights=[]
            for x,y,z,rx,ry,w in rings:
                for i in range(segments):
                    a=tau*i/segments
                    verts.append((x+rx*cos(a),y+ry*sin(a),z))
                    weights.append(w)
            polys.append(tuple(reversed(range(segments))))
            for r in range(len(rings)-1):
                for i in range(segments):
                    j=(i+1)%segments
                    polys.append((r*segments+i,r*segments+j,(r+1)*segments+j,(r+1)*segments+i))
            polys.append(tuple(range(len(verts)-segments,len(verts))))
            return weighted_mesh(label,verts,polys,weights,mat)

        def weighted_mesh(label,verts,polys,weights,mat):
            o=stage.mesh(name+" / "+label,verts,polys,mat,self.obj)
            for i,w in enumerate(weights):
                for key,value in w.items():
                    group=o.vertex_groups.get(key) or o.vertex_groups.new(name=key)
                    group.add([i],value,"REPLACE")
            for poly in o.data.polygons: poly.use_smooth=True
            mod=o.modifiers.new("Clothing follows skeleton","ARMATURE")
            mod.object=self.obj
            mod.use_deform_preserve_volume=True
            return o
        def body(label,rows,mat):
            return skinmesh(label,[(0,y,z,xr,yr,{"hips":1-sp,"spine":sp}) for z,xr,yr,y,sp in rows],mat,24)
        body("jacket",[(.850,.210,.167,.014,0),(.89,.216,.167,.014,0),(.966,.222,.168,.006,.12),
            (1.11,.195,.133,0,.58),(1.24,.218,.153,-.003,.94),(1.35,.245,.164,-.001,1),
            (1.412,.228,.14,.006,1),(1.453,.139,.118,.008,1),(1.469,.095,.102,.008,1)],jacket)
        body("ribbed hem",[(.844,.210,.171,.014,0),(.875,.216,.174,.014,0)],trim)
        body("collar",[(1.425,.119,.110,.006,1),(1.472,.104,.104,.003,1),(1.49,.098,.098,.005,1)],trim)
        dark=material(name+" / sole","41404a")
        cream=material(name+" / shoe leather","ab9e8d")
        # Sew both leg openings into a single seat. The shared inseam and waist
        # stay closed at any hip angle, including the deep recovery squat.
        verts=[]; faces=[]; weights=[]; seam={}; waist_boundary=[]
        def vertex(x,y,z,weight):
            verts.append((x,y,z)); weights.append(weight)
            return len(verts)-1
        for side in (-1,1):
            tag=str(side); previous=[]
            for z,cx,cy,rx,ry,pel,shin in (
                (.116,.148,.008,.068,.074,0,1),(.153,.148,.006,.076,.083,0,1),
                (.29,.145,0,.084,.093,0,.99),(.44,.139,-.04,.094,.106,0,.76),
                (.49,.139,-.044,.098,.110,0,.50),(.55,.135,-.034,.096,.112,0,.22),
                (.69,.124,-.012,.115,.126,.04,.02),(.78,.112,.002,.122,.138,.26,0),
                (.84,.107,.005,.107,.138,.82,0)):
                ring=[]
                for j in range(16):
                    angle=tau*j/16
                    x=side*cx+rx*cos(angle); y=cy+ry*sin(angle)
                    inside=side*cos(angle) < 1e-6
                    w={"hips":pel,"thigh"+tag:1-pel-shin,"shin"+tag:shin}
                    if z==.84 and inside:
                        # Both sides use exactly the same nine inseam vertices.
                        key=round(sin(angle),5)
                        if key not in seam:
                            seam[key]=vertex(0,y,z-.087*abs(cos(angle)),{"hips":1})
                        idx=seam[key]
                    else:
                        idx=vertex(x,y,z,w)
                    ring.append(idx)
                    if z==.84 and (not inside or abs(cos(angle))<1e-6):
                        waist_boundary.append(idx)
                if previous:
                    faces.extend((previous[j],previous[(j+1)%16],ring[(j+1)%16],ring[j]) for j in range(16))
                else:faces.append(tuple(reversed(ring)))
                previous=ring
        from math import atan2
        previous=sorted(set(waist_boundary),key=lambda j:atan2(verts[j][1]-.005,verts[j][0]))
        angles=[atan2((verts[j][1]-.005)/.138,verts[j][0]/.21) for j in previous]
        for z,rx,ry in ((.89,.205,.152),(.946,.195,.145),(.97,.187,.135)):
            ring=[vertex(rx*cos(a),.005+ry*sin(a),z,{"hips":1}) for a in angles]
            faces.extend((previous[j-1],previous[j],ring[j],ring[j-1]) for j in range(len(ring)))
            previous=ring
        faces.append(tuple(previous))
        weighted_mesh("trousers / sewn seat and inseam",verts,faces,weights,pants)
        for side in (-1,1):
            tag=str(side)
            def shoe(z,y,rx,ry):
                return (side*.148,y,z,rx,ry,{"foot"+tag:1})
            skinmesh("trainer", [shoe(.014,-.056,.086,.146),shoe(.027,-.058,.09,.15),
                shoe(.053,-.061,.093,.149),shoe(.079,-.055,.091,.139),shoe(.102,-.043,.084,.118),
                shoe(.130,-.015,.076,.087),shoe(.15,.005,.072,.076)],cream,24)
            skinmesh("rubber foxing", [shoe(.009,-.058,.084,.146),shoe(.018,-.058,.089,.151),
                shoe(.031,-.059,.091,.152)],dark,24)
            for j in range(3):
                y=-.109+j*.025
                z=.121+j*.010
                w={"foot"+tag:1}
                skinmesh("woven lace",[(side*.148,y,z-.003,.046,.006,w),
                    (side*.148,y,z+.004,.046,.006,w)],dark,14)
            def sleeve(z,x,y,rx,ry,ch,fore):
                return (side*x,y,z,rx,ry,{"spine":ch,"upper"+tag:1-ch-fore,"fore"+tag:fore})
            skinmesh("set-in sleeve", [sleeve(1.425,.192,.002,.071,.089,.68,0),
                sleeve(1.39,.212,0,.089,.092,.30,0),sleeve(1.33,.231,0,.085,.089,.06,0),
                sleeve(1.22,.257,.006,.071,.075,0,.03),sleeve(1.15,.270,.008,.068,.071,0,.24),
                sleeve(1.115,.278,.008,.068,.071,0,.5),sleeve(1.07,.282,0,.062,.063,0,.83),
                sleeve(.97,.288,-.021,.053,.058,0,1),sleeve(.865,.291,-.043,.044,.048,0,1)][::-1],jacket)
            skinmesh("knit cuff",[sleeve(.854,.291,-.045,.042,.044,0,1),sleeve(.882,.291,-.039,.046,.048,0,1)],trim)
            hand={"hand"+tag:1}
            skinmesh("palm",[(side*.291,-.052,z,rx,ry,hand) for z,rx,ry in
                ((.765,.023,.020),(.783,.039,.026),(.811,.048,.028),(.838,.043,.028),(.863,.030,.025))],skin)
            for j in range(4):
                x=side*.291+(j-1.5)*.020
                tip=.737+.008*abs(j-1)
                finger=skinmesh("fingers",[(x,-.066,tip,.008,.010,hand),(x,-.063,tip+.009,.012,.013,hand),
                    (x,-.054,.791,.011,.014,hand)],skin,8)
                if name=="Старшак 1":
                    finger.shape_key_add(name="Rest")
                    curl=finger.shape_key_add(name="Closed fingers")
                    for v in curl.data:
                        bend=max(0,min(1,(.793-v.co.z)/(.793-tip)))
                        v.co.y-=.036*sin(bend*2.50)
                        v.co.z+=.059*bend*bend
                    for frame,value in ((1000,0),(1030,1),(1062,1),(1090,0)):
                        curl.value=value
                        curl.keyframe_insert(data_path="value",frame=frame)
            skinmesh("thumb",[(side*.249,-.069,.779,.012,.014,hand),(side*.249,-.070,.80,.017,.017,hand),
                      (side*.260,-.059,.825,.019,.018,hand)],skin,10)
        if name=="Старшак 2":
            pouch={"hand1":1}
            paper=material("Folded newsprint","aea087")
            px=.294; py=-.093
            skinmesh("paper cone",[(px,py,.737,.010,.009,pouch),(px,py,.802,.041,.035,pouch),
                (px,py,.874,.057,.044,pouch)],paper,14)
            skins=material("Sunflower husks","343032")
            for j in range(13):
                angle=j*2.4
                x=px+.035*cos(angle)*(j/13)**.5; y=py+.025*sin(angle)*(j/13)**.5
                skinmesh("sunflower seeds",[(x,y,.871,.007,.012,pouch),
                    (x+.002,y,.882,.004,.008,pouch)],skins,6)
        chest=stage.pivot(name+" / neck mount",(0,0,0),self.obj)
        chest.parent_type="BONE"; chest.parent_bone="spine"
        b=self.obj.data.bones["spine"]
        chest.matrix_parent_inverse=(b.matrix_local@Matrix.Translation((0,b.length,0))).inverted()
        self.head=stage.pivot(name+" head",(0,.01,1.581),chest)
        skull=stage.pivot(name+" skull",(0,-.026,.085),self.head)
        face(stage,name,skull,self.head,chest,skin,cheek,hair,dark)
        if hat or name=="Димон":
            stage.loft("Beanie",[(0,0,.045,.172,.158),(0,0,.117,.178,.168),
                (.008,.012,.178,.153,.144),(.022,.016,.205,.078,.073)],trim,sides=18,parent=skull)
        if name=="Молодой Вован":
            for side in (-1,1):
                for z in (1.291,1.308):
                    pts=[(side*x,y,z+dz) for x,y,dz in ((.025,-.156,0),(.12,-.141,.012),(.196,-.083,.022))]
                    for a,b in zip(pts,pts[1:]):stage.tube(a,b,.006,cream,parent=chest)
        self.obj.select_set(False)

    def setrot(self,key,q,frame):
        _,_,rest=self.rest[key]
        parent=self.rots.get(self.parents[key],Quaternion())
        rot=rest.inverted()@parent.inverted()@q@rest
        if key in self.previous: rot.make_compatible(self.previous[key])
        self.previous[key]=rot.copy()
        p=self.obj.pose.bones[key]
        p.rotation_quaternion=rot
        p.keyframe_insert(data_path="rotation_quaternion",frame=frame)
        self.rots[key]=q

    def torso(self,hip,lean,roll,twist,frame):
        q=Quaternion(Z,twist)@Quaternion((0,1,0),roll)@Quaternion((1,0,0),lean)
        pelvis=Quaternion((1,0,0),lean*.43)
        p=self.obj.pose.bones["hips"]
        p.location=self.rest["hips"][2].inverted()@(hip-HIP)
        p.keyframe_insert(data_path="location",frame=frame)
        self.setrot("hips",pelvis,frame)
        self.setrot("spine",q,frame)
        self.rots["socket-1"]=self.rots["socket1"]=pelvis
        self.hip=hip; self.pelvis=pelvis; self.chest=q
        self.spine=hip+pelvis@V((0,0,.16))

    def joint(self,side,arm):
        k=("upper" if arm else "thigh")+str(side)
        pos=self.rest[k][0]
        if arm:return self.spine+self.chest@(pos-V((0,0,1.08)))
        return self.hip+self.pelvis@(pos-HIP)

    def limb(self,side,arm,target,pole,endrot,frame):
        a,b,c=[s+str(side) for s in (("upper","fore","hand") if arm else ("thigh","shin","foot"))]
        start=self.joint(side,arm)
        d1=self.rest[a][1]-self.rest[a][0]; d2=self.rest[b][1]-self.rest[b][0]
        delta=target-start; axis=delta.normalized()
        dist=max(.03,min(delta.length,d1.length+d2.length-.0003))
        along=(d1.length_squared-d2.length_squared+dist*dist)/(2*dist)
        bend=(pole-axis*pole.dot(axis)).normalized()
        mid=start+axis*along+bend*max(0,d1.length_squared-along*along)**.5
        end=start+axis*dist
        parent=self.rots[self.parents[a]]
        qa=(parent@d1).rotation_difference(mid-start)@parent
        qb=(qa@d2).rotation_difference(end-mid)@qa
        self.setrot(a,qa,frame); self.setrot(b,qb,frame)
        self.setrot(c,endrot if endrot is not None else qb,frame)
        return end
