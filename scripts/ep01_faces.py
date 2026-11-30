"""One continuous neck, jaw and facial surface with a recessed oral cavity."""
from math import cos, pi, radians, sin

import bpy

from ep01_geometry import material
from ep01_speech import animate_speech


def build_skin(stage, name, skull, head, chest, skin, lip, lining, enamel):
    # Heights are relative to the eyes. The three lowest rings blend into the collar.
    rings = [
        ("collar", -.224, .075, .069, .027),
        ("neck base", -.183, .067, .062, .029),
        ("neck middle", -.151, .064, .064, .032),
        ("nape", -.131, .070, .070, .034),
        ("under chin", -.153, .082, .098, .012),
        ("chin", -.127, .105, .114, .002),
        ("jaw", -.098, .125, .121, .002),
        ("mental fold", -.082, .133, .117, .001),
        ("lower vermilion", -.068, .138, .126, .002),
        ("lower rim", -.061, .139, .130, .002),
        ("upper rim", -.059, .139, .130, .002),
        ("upper vermilion", -.053, .140, .127, .002),
        ("philtrum", -.044, .142, .121, .002),
        ("malar", -.021, .151, .125, .003),
        ("eyes", .009, .151, .127, .003),
        ("brow", .044, .153, .127, .004),
        ("forehead", .095, .150, .125, .010),
        ("crown", .139, .123, .112, .012),
    ]
    sides = 48
    lip_span = 3
    lower = next(i for i, row in enumerate(rings) if row[0] == "lower rim")
    vertices, open_pose, faces, slots = [], [], [], []

    def vertex(x, y, z, dy=0, dz=0):
        vertices.append((x,y,z))
        open_pose.append((x,y+dy,z+dz))
        return len(vertices)-1

    def polygon(indices, slot=0):
        faces.append(indices)
        slots.append(slot)

    for label, height, width, depth, offset in rings:
        for i in range(sides):
            angle = 2*pi*i/sides
            front = max(cos(angle), 0)
            x, y = width*sin(angle), offset-depth*cos(angle)
            # The mandible rises toward the ears. Lip relief only changes the muzzle.
            jaw_rise = {"under chin":.071, "chin":.060, "jaw":.043,
                        "mental fold":.032, "lower vermilion":.024,
                        "lower rim":.022, "upper rim":.022,
                        "upper vermilion":.020, "philtrum":.015, "malar":.008}
            if label in ("malar","eyes","brow") and front > .5:
                socket = max(0, 1 - ((abs(x)-.058)/.046)**2)
                y += socket * (.013 if label=="eyes" else .005)
            z = height + jaw_rise.get(label,0)*(1-front)
            t = abs(sin(angle))/sin(2*pi*lip_span/sides)
            center = max(0, 1-t*t) if front>0 else 0
            lip_rows = ("lower vermilion","lower rim","upper rim","upper vermilion")
            if label in lip_rows:
                y = .002-.121*cos(angle)
                z = height+.022*(1-front)
            if label in lip_rows and front>0:
                edge = max(0,1-abs(1-t)*2)
                z += (-.058-height)*edge*.94
                # Give the lips relief only inside the muzzle. The cheeks and
                # rear silhouette follow a single continuous jaw profile.
                y = .002-(.121+(.004 if "rim" in label else .002)*center)*cos(angle)
                y -= .003*center
                if label=="upper vermilion":
                    z += .0015*center*(1-abs(t-.38)*2)
            weight = {"under chin":.45, "chin":.68, "jaw":.55,
                      "mental fold":.58, "lower vermilion":.97,
                      "lower rim":1}.get(label, 0)
            if label not in ("collar","neck base","neck middle","nape"):
                back = max(0,-cos(angle))
                rear_depth = .117+.105*(height+.1)
                y += back*(.007-rear_depth*cos(angle)-y)
            jaw_falloff = .85+.15*center if label in ("chin","jaw","under chin") else .38+.62*center
            opening = weight*front*(center if label in lip_rows else jaw_falloff)
            vertex(x,y,z, .005*opening, -.030*opening)

    def ring(row, col):
        return row*sides + col%sides

    for row in range(len(rings)-1):
        for i in range(sides):
            is_lip = i<lip_span or i>=sides-lip_span
            if row == lower and is_lip:
                continue
            slot = int(is_lip and row in (lower-1,lower+1))
            polygon((ring(row,i),ring(row,i+1),ring(row+1,i+1),ring(row+1,i)),slot)
    polygon(tuple(reversed(range(sides))))
    polygon(tuple(ring(len(rings)-1,i) for i in range(sides)))

    # Shared lip edges lead into the mouth. Each strip is a quad, including the corners.
    rear_top, rear_bottom = [], []
    for i in range(-lip_span,lip_span+1):
        x,y,z = vertices[ring(lower+1,i)]
        rear_top.append(vertex(x*.91,y+.014,z+.002))
        rear_bottom.append(vertex(x*.91,y+.017,z-.005,.003,-.022))
    for i in range(2*lip_span):
        col=i-lip_span
        polygon((ring(lower+1,col+1),ring(lower+1,col),rear_top[i],rear_top[i+1]),2)
        polygon((ring(lower,col),ring(lower,col+1),rear_bottom[i+1],rear_bottom[i]),2)
        polygon((rear_bottom[i],rear_bottom[i+1],rear_top[i+1],rear_top[i]),2)
    for col,j in ((-lip_span,0),(lip_span,2*lip_span)):
        polygon((ring(lower,col),rear_bottom[j],rear_top[j],ring(lower+1,col)),2)

    # Upper teeth stay with the maxilla and are occluded by the lips at rest.
    teeth=[]
    for i in range(-lip_span,lip_span+1):
        x,y,z=vertices[ring(lower+1,i)]
        teeth.append((vertex(.80*x,y+.007,z+.005),vertex(.80*x,y+.007,z+.002,0,-.007)))
    for a,b in zip(teeth,teeth[1:]):
        polygon((a[1],b[1],b[0],a[0]),3)

    obj=stage.mesh(name+" face",vertices,faces,skin,skull)
    for mat in (lip,lining,enamel):
        obj.data.materials.append(mat)
    for poly,slot in zip(obj.data.polygons,slots):
        poly.material_index=slot
        poly.use_smooth = slot in (0,1)
    obj.shape_key_add(name="Rest")
    opened=obj.shape_key_add(name="Speech / jaw and lower lip")
    for v,position in zip(opened.data,open_pose):
        v.co=position
    driver=opened.driver_add("value").driver
    driver.type="AVERAGE"
    target=driver.variables.new().targets[0]
    target.id=head
    target.data_path='["speech_open"]'

    bpy.context.view_layer.update()
    bind=chest.matrix_world.inverted() @ obj.matrix_world
    for row,weight in enumerate((1.0, .85, .5, .17)):
        hook=obj.modifiers.new("Chest attachment / "+rings[row][0],"HOOK")
        hook.object=chest
        hook.matrix_inverse=bind
        hook.strength=weight
        hook.vertex_indices_set(list(range(row*sides,(row+1)*sides)))


def face(stage,name,skull,head,chest,skin,cheek,hair,dark):
    white=material(name+" / sclera","e4dcc9")
    iris=material(name+" / iris","545647" if name=="Санька" else "514539")
    lip=material(name+" / lip","af7064" if name=="Димон" else "a66a54")
    lining=material(name+" / oral cavity","44282a")
    head["speech_open"]=0.0
    head.id_properties_ui("speech_open").update(min=0.0,max=1.0,
        description="Key from closed (0) to open (1) for dialogue.")
    build_skin(stage,name,skull,head,chest,skin,lip,lining,white)
    for side in (-1,1):
        eye=stage.pivot("Eye socket",(side*.058,-.110,.019),skull)
        eye.rotation_euler.z=side*radians(17)
        stage.oval((0,0,0),(.028,.006,.010),white,sides=16,parent=eye)
        stage.oval((0,-.005,0),(.009,.002,.009),iris,parent=eye)
        stage.oval((0,-.0068,0),(.0045,.001,.006),dark,parent=eye)
        stage.oval((-.002,-.008,.003),(.0017,.0007,.0017),white,parent=eye)
        for upper in (True, False):
            sign=1 if upper else -1
            points,closed,quads=[],[],[]
            for i in range(17):
                u=(i-8)/8
                arch=max(0,1-u*u)**.65
                for rim in range(3):
                    x=.031*u
                    z=.002*side*u+sign*arch*((.008 if upper else .006)+rim*.007)
                    y=-.009+u*u*.010+(.0,.002,.012)[rim]
                    points.append((x,y,z))
                    closed.append((x,y,z-(sign*(.008 if upper else .006)+.002)*arch*(1-rim/2)))
                if i:
                    k=i*3
                    for j in (k-3,k-2):
                        quads.append((j,j+1,j+4,j+3))
            lid=stage.mesh("Upper eyelid" if upper else "Lower eyelid",points,quads,skin,eye)
            for poly in lid.data.polygons:
                poly.use_smooth=True
            lid.shape_key_add(name="Relaxed")
            blink=lid.shape_key_add(name="Blink")
            for vert,co in zip(blink.data,closed):
                vert.co=co
            moments={"Димон":(87,196,338),"Санька":(111,260,393),
                     "Молодой Вован":(945,1024,1222,1408)}[name]
            for frame in moments:
                for offset,value in ((0,0),(3,1),(5,.76),(9,0)):
                    blink.value=value
                    blink.keyframe_insert(data_path="value",frame=frame+offset)
        stage.tube((side*.031,-.120,.040),(side*.088,-.099,.042),.0055,hair,
                   end_radius=.0035,parent=skull)
        stage.oval((side*.144,.012,-.002),(.018,.021,.029),skin,parent=skull)
        stage.oval((side*.156,.009,0),(.005,.012,.015),cheek,parent=skull)
    stage.loft("Nose bridge",[(0,-.128,-.034,.024,.012),(0,-.139,-.024,.025,.019),
                              (0,-.127,-.009,.015,.012),(0,-.116,.033,.013,.008)],
               skin,sides=12,parent=skull)
    for side in (-1,1):
        stage.oval((side*.019,-.134,-.031),(.012,.012,.007),skin,parent=skull)
        stage.oval((side*.016,-.141,-.035),(.005,.004,.0025),cheek,parent=skull)
    animate_speech(head, {"Димон":"dimon", "Санька":"seryoga", "Молодой Вован":"vovan"}[name])
    if name!="Димон":
        for side in (-1,1):
            for x,w,z in ((.035,.038,.063),(.093,.024,.079)):
                verts=[(side*(x-w),-.104,.118),(side*(x+w),-.096,.114),
                       (side*(x+w*.65),-.111,z+.010),(side*(x-w*.6),-.119,z)]
                stage.mesh("Fringe",verts,[(3,2,1,0) if side==1 else (0,1,2,3)],hair,skull)
            stage.oval((side*.134,.005,.044),(.022,.061,.046),hair,parent=skull)
        if name=="Молодой Вован":
            stage.oval((0,.077,.016),(.134,.071,.104),hair,parent=skull)
