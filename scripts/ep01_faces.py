"""Sculpted faces with continuous necks, fitted hairlines and two speech poses."""
from bisect import bisect_right
from dataclasses import dataclass
from math import cos, exp, pi, radians, sin

import bpy

from ep01_geometry import material, rgb
from ep01_speech import animate_speech


@dataclass(frozen=True)
class FaceStyle:
    actor: str
    jaw: float
    mouth: float
    nose: float
    corner: float
    smirk: float
    upper_lip: str
    lower_lip: str
    iris: str
    blinks: tuple


STYLES = {
    "Димон": FaceStyle("dimon",.954,.95,.94,.003,-.0009,"975d61","bf827c","5c6462",(87,196,338)),
    "Санька": FaceStyle("seryoga",1.034,1.01,1.02,.005,.0015,"995b52","c48173","59614f",(111,260,393)),
    "Молодой Вован": FaceStyle("vovan",1.009,.99,1.01,.0035,.0009,"96584f","bd796b","5b5540",(945,1024,1222,1408)),
    "Тётя Зина": FaceStyle("neighbor",.989,.91,1.10,-.002,-.0007,"925257","b87775","646459",(1065,1143)),
}


def speech_driver(key, head, control):
    driver=key.driver_add("value").driver
    driver.type="AVERAGE"
    target=driver.variables.new().targets[0]
    target.id=head
    target.data_path=f'["{control}"]'


def complexion(obj, skin):
    """Keep the color subtle across the cheeks, the nose and the chin."""
    mesh=obj.data
    attr=mesh.color_attributes.new(name="Skin tone",type="FLOAT_COLOR",domain="POINT")
    base=skin.diffuse_color[:3]
    warmth=rgb("d88e82")
    jaw=rgb("967a77")
    for item,vertex in zip(attr.data,mesh.vertices):
        x,y,z=vertex.co
        front=max(0,min(1,-y/.106))
        flush=front*(.095*exp(-((abs(x)-.083)/.054)**2-((z+.025)/.065)**2)
                     +.103*exp(-(x/.04)**2-((z+.030)/.022)**2))
        shade=.095*front*exp(-(x/.095)**2-((z+.107)/.036)**2)
        item.color=(*(c*(1-flush-shade)+r*flush+b*shade
                       for c,r,b in zip(base,warmth,jaw)),1)
    mat=skin.copy()
    mat.name=obj.name+" / complexion"
    nodes=mat.node_tree.nodes
    tint=nodes.new("ShaderNodeVertexColor")
    tint.layer_name=attr.name
    surface=nodes.get("Principled BSDF")
    surface.inputs["Roughness"].default_value=.73
    mat.node_tree.links.new(tint.outputs["Color"],surface.inputs["Base Color"])
    mesh.materials[0]=mat


def head_profile():
    # A continuous cross-section through neck, cheeks and skull. The tightly
    # spaced mouth rings sample this curve, so their density cannot stripe the side.
    heights=(-.224,-.183,-.155,-.130,-.096,-.051,.012,.084,.140)
    channels=(
        (.075,.067,.068,.096,.121,.141,.151,.152,.123),
        (.069,.062,.074,.102,.117,.123,.126,.127,.112),
        (.027,.029,.026,.014,.006,.004,.004,.009,.012),
    )
    slopes=[]
    for channel in channels:
        d=[(b-a)/(hi-lo) for a,b,lo,hi in zip(channel,channel[1:],heights,heights[1:])]
        slopes.append([d[0],*(2*a*b/(a+b) if a*b>0 else 0. for a,b in zip(d,d[1:])),d[-1]])

    def section(height):
        i=max(0,min(len(heights)-2,bisect_right(heights,height)-1))
        span=heights[i+1]-heights[i]
        t=max(0,min(1,(height-heights[i])/span))
        return tuple((2*t**3-3*t*t+1)*v[i]+(t**3-2*t*t+t)*span*m[i]
                     +(-2*t**3+3*t*t)*v[i+1]+(t**3-t*t)*span*m[i+1]
                     for v,m in zip(channels,slopes))
    return section


def build_skin(stage, name, skull, head, chest, skin, style):
    rings = [
        ("collar", -.224), ("neck base", -.183), ("neck middle", -.162),
        ("nape", -.149), ("under chin", -.136), ("chin", -.117),
        ("jaw", -.093), ("mental fold", -.080), ("lower vermilion", -.068),
        ("lower rim", -.058), ("upper rim", -.056), ("upper vermilion", -.049),
        ("philtrum", -.040), ("nose tip", -.028), ("malar", -.011),
        ("eyes", .013), ("brow", .043), ("forehead", .092), ("crown", .140),
    ]
    section=head_profile()
    tips = {"philtrum":.009,"nose tip":.040,"malar":.028,"eyes":.015,"brow":.006}
    lips = ("lower vermilion","lower rim","upper rim","upper vermilion")
    sides, lip_span = 64, 4
    lower=next(i for i,row in enumerate(rings) if row[0]=="lower rim")
    vertices,opened,rounded,faces,slots=[],[],[],[],[]

    def vertex(x,y,z, dz=0., dy=0., round_weight=0.):
        vertices.append((x,y,z))
        opened.append((x,y+dy,z+dz))
        rounded.append((x*(1-.23*round_weight),y-.009*round_weight,z))
        return len(vertices)-1

    def polygon(indices,slot=0):
        faces.append(indices)
        slots.append(slot)

    for label,height in rings:
        width,depth,offset=section(height)
        jaw=1+(style.jaw-1)*exp(-((height+.087)/.060)**2)
        lift=.022*exp(-((height+.110)/.062)**2)
        rear=.010*exp(-((height-.048)/.103)**2)
        for i in range(sides):
            angle=2*pi*i/sides
            c=cos(angle)
            front=max(0,c)
            x=width*sin(angle)*jaw
            if label in lips and front>.7:
                x*=1+(style.mouth-1)*front**8
            y=offset-depth*c+max(0,-c)**2*rear
            z=height+lift*(1-front)
            if label in ("nose tip","malar","eyes","brow") and front>.5:
                socket=exp(-((abs(x)-.059)/.034)**2)
                y+=socket*{"nose tip":.001,"malar":.005,"eyes":.010,"brow":.004}[label]
            if label in tips and front>.64:
                y-=tips[label]*style.nose*exp(-(x/(.025 if label=="nose tip" else .019))**2)
            u=sin(angle)/sin(2*pi*lip_span/sides)
            t=abs(u)
            arch=max(0,1-t*t)**.60 if front>0 else 0
            round_weight=0.
            dz,dy=0.,0.
            if label in lips and front>0:
                seam=-.057+style.corner*min(1,t)**2+style.smirk*max(-1,min(1,u))
                thickness={"lower vermilion":-.0095,"lower rim":-.0006,
                           "upper rim":.0008,"upper vermilion":.0085}[label]
                cupids_bow=.0026*exp(-((t-.36)/.23)**2) if label=="upper vermilion" else 0.
                lip_z=seam+(thickness+cupids_bow)*max(.07,arch)
                fade=max(0,min(1,(1.53-t)/.53))
                z+=(lip_z-z)*fade
                y-=arch*(.011 if label in ("lower rim","upper rim") else .0055)
                dz={"lower vermilion":-.023,"lower rim":-.028,"upper rim":.0035,
                    "upper vermilion":.0024}[label]*arch
                dy=.003*arch if label.startswith("lower") else 0.
                round_weight=fade*front
            elif label in ("under chin","chin","jaw","mental fold"):
                dz={"under chin":-.003,"chin":-.008,"jaw":-.012,"mental fold":-.014}[label]*front**4
                dy=.0035*front**4
                round_weight=.34*arch if label=="mental fold" else 0.
            vertex(x,y,z,dz,dy,round_weight)

    def ring(row,col):
        return row*sides+col%sides

    for row in range(len(rings)-1):
        for i in range(sides):
            lip=i<lip_span or i>=sides-lip_span
            if row==lower and lip:
                continue
            slot=0
            if lip and row in (lower-1,lower+1):
                slot=1 if row==lower+1 else 2
            polygon((ring(row,i),ring(row,i+1),ring(row+1,i+1),ring(row+1,i)),slot)
    polygon(tuple(reversed(range(sides))))
    polygon(tuple(ring(len(rings)-1,i) for i in range(sides)))

    top,bottom,teeth=[],[],[]
    for i in range(-lip_span,lip_span+1):
        edge=max(0,1-(i/lip_span)**2)**.60
        x,y,z=vertices[ring(lower+1,i)]
        top.append(vertex(x*.91,y+.016,z+.003,.002*edge,0,.94))
        bottom.append(vertex(x*.91,y+.018,z-.005,-.024*edge,.002,.94))
        # The upper row sits well behind the lip and shows only during speech.
        teeth.append((vertex(.86*x,y+.009,z+.004,.002*edge,0,.88),
                      vertex(.86*x,y+.009,z-.0047*edge,.002*edge,0,.88)))
    for i in range(2*lip_span):
        col=i-lip_span
        polygon((ring(lower+1,col+1),ring(lower+1,col),top[i],top[i+1]),3)
        polygon((ring(lower,col),ring(lower,col+1),bottom[i+1],bottom[i]),3)
        polygon((bottom[i],bottom[i+1],top[i+1],top[i]),3)
    for col,j in ((-lip_span,0),(lip_span,2*lip_span)):
        polygon((ring(lower,col),bottom[j],top[j],ring(lower+1,col)),3)
    for a,b in zip(teeth,teeth[1:]):
        polygon((a[1],b[1],b[0],a[0]),4)

    face=stage.mesh(name+" face",vertices,faces,skin,skull)
    for label,color,roughness in (("upper lip",style.upper_lip,.56),("lower lip",style.lower_lip,.52),
                                  ("mouth interior","49282b",.73),("teeth","d8c8b1",.64)):
        surface=material(name+" / "+label,color)
        surface.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value=roughness
        face.data.materials.append(surface)
    for poly,slot in zip(face.data.polygons,slots):
        poly.material_index=slot
        poly.use_smooth=slot!=4
    complexion(face,skin)
    face.shape_key_add(name="Rest")
    for label,control,pose in (("Speech / jaw and lower lip","speech_open",opened),
                                ("Speech / rounded lips","speech_round",rounded)):
        key=face.shape_key_add(name=label)
        for vert,position in zip(key.data,pose):
            vert.co=position
        speech_driver(key,head,control)

    bpy.context.view_layer.update()
    bind=chest.matrix_world.inverted() @ face.matrix_world
    for row,weight in enumerate((1.0,.86,.54,.19,.04)):
        hook=face.modifiers.new("Chest attachment / "+rings[row][0],"HOOK")
        hook.object=chest
        hook.matrix_inverse=bind
        hook.strength=weight
        hook.vertex_indices_set(list(range(row*sides,(row+1)*sides)))


def hair_cap(stage,name,skull,hair):
    count=32
    verts=[]
    for row in range(4):
        for i in range(count):
            angle=i*2*pi/count
            c,s=cos(angle),sin(angle)
            fringe=.069+.012*cos(angle*5+.42)+.006*sin(angle*11)
            if c<.35:
                side=max(0,1-abs(c-.06)/.3)
                fringe=.040+.065*min(0,c)-.018*side
            if name=="Тётя Зина":
                fringe+=.014+.008*sin(angle*3)
            if row==0:
                x,y,z=.149*s,.009-.127*c,fringe
            elif row==1:
                x,y,z=.159*s,.013-.139*c,fringe*.60+.047
            elif row==2:
                x,y,z=.147*s,.014-.126*c,.143+.009*cos(angle*3)
            else:
                x,y,z=.086*s,.015-.072*c,.177+.012*cos(angle+1)
            verts.append((x,y,z))
    quads=[(row*count+i,row*count+(i+1)%count,(row+1)*count+(i+1)%count,(row+1)*count+i)
           for row in range(3) for i in range(count)]
    quads.append(tuple(3*count+i for i in range(count)))
    shell=stage.mesh(name+" / continuous hairline",verts,quads,hair,skull)
    for poly in shell.data.polygons:
        poly.use_smooth=True
    if name=="Тётя Зина":
        stage.oval((0,.121,.137),(.071,.061,.071),hair,sides=13,parent=skull,name="Tied bun")


def eyes_and_brows(stage,name,skull,skin,cheek,hair,dark,style):
    white=material(name+" / sclera","dad0bd")
    iris=material(name+" / iris",style.iris)
    lid_rim=material(name+" / eyelid rim","9b7061")
    for side in (-1,1):
        eye=stage.pivot("Eye socket",(side*.058,-.110,.019),skull)
        eye.rotation_euler.z=side*radians(15)
        stage.oval((0,0,0),(.027,.0056,.009),white,sides=16,parent=eye)
        gaze=stage.pivot("Gaze",(0,-.0048,.0006),eye)
        stage.oval((0,0,0),(.0082,.0018,.0082),iris,sides=12,parent=gaze)
        stage.oval((0,-.00165,0),(.0045,.001,.0057),dark,sides=12,parent=gaze)
        stage.oval((-.0022,-.00255,.0027),(.00145,.00075,.0012),white,sides=10,parent=gaze)
        for f,offset in ((style.blinks[0]-15,-.002),(style.blinks[0]+22,.0012),
                         (style.blinks[-1]-23,.002),(style.blinks[-1]+20,-.001)):
            gaze.location.x=offset
            gaze.keyframe_insert(data_path="location",frame=f)
        for upper in (True,False):
            sign=1 if upper else -1
            points,closed,quads=[],[],[]
            for i in range(19):
                u=(i-9)/9
                arch=max(0,1-u*u)**.65
                edge=.0067 if upper else .0048
                for rim in range(4):
                    x=.030*u
                    rise=(.0,.00135,.008,.019) if upper else (.0,.0011,.005,.014)
                    depth=(.0,.0001,.004,.015) if upper else (.0,.0015,.0085,.022)
                    z=.0016*side*u+sign*arch*(edge+rise[rim])
                    y=-.0085+u*u*.009+depth[rim]
                    points.append((x,y,z))
                    closed.append((x,y,z-(sign*edge+.0015)*arch*(1-rim/3)))
                if i:
                    k=i*4
                    for j in (k-4,k-3,k-2):
                        quads.append((j,j+1,j+5,j+4))
            lid=stage.mesh("Upper eyelid" if upper else "Lower eyelid",points,quads,skin,eye)
            lid.data.materials.append(lid_rim)
            for i,poly in enumerate(lid.data.polygons):
                poly.use_smooth=True
                poly.material_index=int(upper and i%3==0)
            lid.shape_key_add(name="Relaxed")
            blink=lid.shape_key_add(name="Blink")
            for vert,co in zip(blink.data,closed):
                vert.co=co
            for f in style.blinks:
                for offset,value in ((0,0),(3,1),(5,.73),(9,0)):
                    blink.value=value
                    blink.keyframe_insert(data_path="value",frame=f+offset)
        brow=[(side*.029,-.123,.040),
              (side*.055,-.117,.046+(style.smirk*side)),
              (side*.078,-.107,.046),
              (side*.094,-.095,.040)]
        verts=[]
        for (x,y,z),r in zip(brow,(.0022,.0038,.0033,.0013)):
            verts.extend(((x,y-.002,z-r),(x,y-.002,z+r),
                          (x,y+.005,z+r),(x,y+.005,z-r)))
        quads=[tuple(reversed(range(4))),tuple(range(12,16))]
        quads.extend((i+j,i+(j+1)%4,i+4+(j+1)%4,i+4+j)
                     for i in (0,4,8) for j in range(4))
        stage.mesh("Tapered brow",verts,quads,hair,skull)
        stage.oval((side*.145,.008,-.006),(.016,.020,.027),skin,sides=10,parent=skull)
        stage.oval((side*.153,.000,-.006),(.006,.010,.016),cheek,sides=10,parent=skull)


def face(stage,name,skull,head,chest,skin,cheek,hair,dark):
    style=STYLES[name]
    for control in ("speech_open","speech_round"):
        head[control]=0.0
        head.id_properties_ui(control).update(min=0.0,max=1.0)
    build_skin(stage,name,skull,head,chest,skin,style)
    if name!="Димон":
        hair_cap(stage,name,skull,hair)
    eyes_and_brows(stage,name,skull,skin,cheek,hair,dark,style)
    animate_speech(head,style.actor)
