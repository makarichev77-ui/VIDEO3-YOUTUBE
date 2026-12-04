"""Episode four wardrobe and cast. Cloth decoration lives on the deforming surfaces."""
from math import atan2, cos, exp, pi, sin, sqrt, tau

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bmesh

from ep01_faces import head_profile
from ep01_geometry import material, rgb


def groom(s, actor, grey=False):
    skull=next(o for o in actor.head.children if o.name.endswith(" skull"))
    old=next(o for o in skull.children if "continuous hairline" in o.name)
    bpy.data.objects.remove(old,do_unlink=True)
    colors=("777775","898782","656564") if grey else ("382b26","49362d","302523")
    mats=[material(actor.name+" / волосы "+str(i),c) for i,c in enumerate(colors)]
    for mat in mats:
        mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value=.60
    profile=head_profile()
    n,steps=144,26
    verts=[]
    def point(a,t):
        # Front hairline, temple recession, short sideburn in front of the ear and low nape.
        c=cos(a)
        edge=.018+.073*max(0,c)**1.5-.061*max(0,-c)
        edge-=.022*exp(-((abs(a)-1.20)/.15)**2)
        edge+=.008*sin(a*2+.6)+.0023*sin(16*a+.33)+(.012 if grey else 0)
        if not grey:
            edge+=.020*exp(-((a+.58)/.40)**2)-.024*exp(-((a-.34)/.55)**2)
        z=edge+(.194-edge)*sin(.5*pi*t)
        if z<=.14:
            rx,ry,cy=profile(z)
        else:
            dome=sqrt(max(.00003,1-((z-.14)/.054)**2))
            rx,ry,cy=.123*dome,.112*dome,.012
        phase=27*(a+.90*t+.28*sin(a+.7)*t)+.80*sin(4*a+.9)
        sw=(.5+.5*cos(phase))**2
        pad=(.0036+.0014*sw+.0025*sin(pi*t))*min(1,(1-t)*9)
        # Match the rear offset and raised nape of the underlying continuous face.
        cy+=max(0,-c)**2*(.014+.009*exp(-((z-.05)/.10)**2))*min(1,6*(1-t))
        if z<.14:
            rx+=.0018
            ry+=.0018
        return ((rx+pad)*sin(a)-.009*t*t,cy-(ry+pad)*cos(a)+.008*t*t,z+.0028*sw*sin(pi*t))
    for j in range(steps):
        for i in range(n):
            verts.append(point(tau*i/n-pi,j/steps))
    verts.append((-.009,.020,.194))
    faces=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i)
           for j in range(steps-1) for i in range(n)]
    faces.extend(((steps-1)*n+i,(steps-1)*n+(i+1)%n,len(verts)-1) for i in range(n))
    cap=s.mesh(actor.name+" / стрижка с боковым пробором",verts,faces,mats[0],skull)
    # Continuous comb direction and colour variation, in rest space, without a cap rim.
    attr=cap.data.color_attributes.new(name="Тон пряди",type="FLOAT_COLOR",domain="POINT")
    for j,v in enumerate(attr.data):
        a=tau*(j%n)/n-pi
        t=min(1,(j//n)/steps)
        phase=27*(a+.90*t+.28*sin(a+.7)*t)+.80*sin(4*a+.9)
        h=.27+.39*(.5+.5*cos(phase))**2+.13*sin(3*a+t)
        fade=(1-min(1,t/.22))**2*(1-max(0,cos(a))**2)
        complexion=bpy.data.materials[actor.name+" / skin"].diffuse_color
        roots=[mats[2].diffuse_color[k]*(1-h)+mats[1].diffuse_color[k]*h for k in range(3)]
        v.color=(*(val*(1-.41*fade)+complexion[k]*.41*fade for k,val in enumerate(roots)),1)
    tint=mats[0].node_tree.nodes.new("ShaderNodeVertexColor")
    tint.layer_name=attr.name
    mats[0].node_tree.links.new(tint.outputs["Color"],mats[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    for p in cap.data.polygons:p.use_smooth=True
    if grey:
        for i in range(3):
            bun=s.oval((0,.121+i*.009,.083+i*.020),(.064-i*.011,.060-i*.004,.046),
                       mats[i],sides=24,parent=skull,name="Седой узел")
            for p in bun.data.polygons:p.use_smooth=True


def tracksuit(actor):
    # Paint in rest coordinates before skinning. The stripes bend with elbows and knees.
    navy,blue,ice,zipper=map(rgb,("203651","356381","f3ecdb","b8b3a5"))
    for obj in actor.obj.children:
        if obj.type!="MESH":continue
        sleeve="set-in sleeve" in obj.name
        leg="trousers /" in obj.name
        body=obj.name.endswith(" / jacket")
        if not (sleeve or leg or body):continue
        m=material(obj.name+" / панели из плащёвки","263e56")
        surf=m.node_tree.nodes["Principled BSDF"]
        surf.inputs["Roughness"].default_value=.49
        surf.inputs["Sheen Weight"].default_value=.24
        coords=obj.data.uv_layers.new(name="Крой")
        obj.data.materials[0]=m
        # The silhouette rings of each trouser leg are interleaved at the inseam.
        levels={}
        for v in obj.data.vertices:
            x,y,z=v.co
            levels.setdefault((round(z,3),x>0),[]).append(v.co.copy())
        for poly in obj.data.polygons:
            values=[]
            for li in poly.loop_indices:
                v=obj.data.vertices[obj.data.loops[li].vertex_index]
                x,y,z=v.co
                if body:
                    values.append((x if y<0 else .6,z-.26*abs(x)))
                else:
                    ring=levels[round(z,3),x>0]
                    xx=[p.x for p in ring]; yy=[p.y for p in ring]
                    midx=(max(xx)+min(xx))/2; midy=(max(yy)+min(yy))/2
                    a=atan2((y-midy)/max(.001,max(yy)-midy),
                            (1 if x>0 else -1)*(x-midx)/max(.001,max(xx)-midx))
                    values.append((a/tau,z))
            if not body and max(i for i,_ in values)-min(i for i,_ in values)>.5:
                values=[(i+1 if i<0 else i,z) for i,z in values]
            for li,val in zip(poly.loop_indices,values):coords.data[li].uv=val
        nodes=m.node_tree.nodes
        links=m.node_tree.links
        uv=nodes.new("ShaderNodeUVMap");uv.uv_map=coords.name
        sep=nodes.new("ShaderNodeSeparateXYZ");links.new(uv.outputs[0],sep.inputs[0])
        def op(kind,a,b=0):
            node=nodes.new("ShaderNodeMath");node.operation=kind
            for port,val in zip(node.inputs,(a,b)):
                if isinstance(val,(float,int)):port.default_value=val
                else:links.new(val,port)
            return node.outputs[0]
        def color(mask,base,overlay):
            mix=nodes.new("ShaderNodeMixRGB")
            links.new(mask,mix.inputs[0])
            if isinstance(base,tuple):mix.inputs[1].default_value=(*base,1)
            else:links.new(base,mix.inputs[1])
            mix.inputs[2].default_value=(*overlay,1)
            return mix.outputs[0]
        u,z=sep.outputs[0],sep.outputs[1]
        if body:
            coat=color(op("GREATER_THAN",z,1.27),navy,blue)
            piping=op("LESS_THAN",op("ABSOLUTE",op("SUBTRACT",z,1.275)),.005)
            coat=color(piping,coat,ice)
            coat=color(op("LESS_THAN",op("ABSOLUTE",u),.0032),coat,zipper)
        else:
            # Three warm white bands around the outer/front quadrant, visible from front and side.
            bands=None
            for center in (-.166,-.093,-.020):
                stripe=op("LESS_THAN",op("ABSOLUTE",op("SUBTRACT",u,center)),.020)
                bands=op("MAXIMUM",bands,stripe) if bands else stripe
            coat=color(bands,navy if leg else blue,ice)
        links.new(coat,surf.inputs["Base Color"])
    # Discard inherited, rigid chest braids from the original episode.
    for obj in list(actor.head.parent.children):
        if obj.name.startswith("Tube") and obj.type=="MESH":
            bpy.data.objects.remove(obj,do_unlink=True)


def teacher(s,rig):
    groom(s,rig,grey=True)
    skull=next(o for o in rig.head.children if o.name.endswith(" skull"))
    bronze=material("Учительница / тонкая бронзовая оправа","725542",metal=.55)
    silver=material("Учительница / седина и блики","b5aea2")
    for side in (-1,1):
        cx=side*.059
        def rim(a):
            x=.039*cos(a)
            return (cx+x,-.128+side*.24*x,.018+.022*sin(a))
        for i in range(28):s.tube(rim(i*tau/28),rim((i+1)*tau/28),.0025,bronze,parent=skull)
        s.tube(rim(0 if side==1 else pi),(side*.151,-.002,.020),.0025,bronze,parent=skull)
        s.tube((side*.016,-.133,.023),(0,-.139,.027),.002,bronze,parent=skull)
        s.tube((side*.092,-.105,.005),(side*.108,-.093,.008),.0014,silver,parent=skull)
    chest=rig.head.parent
    ivory=material("Учительница / воротник блузки","ded7bc")
    for side in (-1,1):
        s.mesh("Отложной воротник",[(side*.010,-.105,1.475),(side*.084,-.070,1.471),
               (side*.132,-.129,1.405),(side*.047,-.161,1.368)],[(0,1,2,3)],ivory,chest)
    s.loft("Ворот блузки",[(0,.009,1.447,.113,.108),(0,.009,1.478,.094,.098)],
           ivory,sides=32,parent=chest)
    for z,depth in ((1.327,.17),(1.24,.157),(1.15,.146)):
        s.oval((0,-depth,z),(.009,.005,.009),bronze,parent=chest,sides=12)


def fit_shoulders(actor):
    for obj in actor.obj.children:
        if not obj.name.startswith(actor.name+" / set-in sleeve"):continue
        bm=bmesh.new()
        bm.from_mesh(obj.data)
        face=max(bm.faces,key=lambda p:p.calc_center_median().z)
        center=face.calc_center_median()
        side=1 if center.x>0 else -1
        # A smoothly convex sleeve head flows into the shoulder of the body.
        a=bmesh.ops.extrude_discrete_faces(bm,faces=[face])["faces"][0]
        for v in a.verts:
            v.co=center+(v.co-center)*.62+Vector((-side*.020,0,.014))
        b=bmesh.ops.extrude_discrete_faces(bm,faces=[a])["faces"][0]
        for v in b.verts:
            v.co=center+(v.co-center)*.41+Vector((-side*.028,0,.018))
        for poly in bm.faces:poly.smooth=True
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()


def age_details(s,rig):
    skull=next(o for o in rig.head.children if o.name.endswith(" skull"))
    skin=next(o for o in skull.children if o.name.endswith(" face"))
    tree=BVHTree.FromPolygons([v.co.copy() for v in skin.data.vertices],
                              [list(face.vertices) for face in skin.data.polygons])
    soft=material("Учительница / мимические складки","aa816e")
    for side in (-1,1):
        for line in (((.083,.009),(.094,.006),(.104,.011)),
                     ((.087,.002),(.097,.001),(.106,.003)),
                     ((.034,-.029),(.043,-.037),(.048,-.045)),
                     ((.053,-.073),(.055,-.078),(.053,-.083))):
            points=[]
            for x,z in line:
                hit=tree.ray_cast(Vector((side*x,-.5,z)),Vector((0,1,0)))[0]
                if hit is not None:points.append(hit+Vector((0,-.0006,0)))
            for a,b in zip(points,points[1:]):
                s.tube(a,b,.00105,soft,end_radius=.0006,sides=5,parent=skull)
