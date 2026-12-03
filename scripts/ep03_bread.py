"""Two fitted halves of the loaf for Natka's decision to share."""
import bmesh
from mathutils import Vector
from ep03_reference_props import rye_material
from ep02_performance import ramp


def share_offset(side,frame):
    opened=ramp(frame,1012,1054)
    return Vector((side*.054*opened,-side*.024*opened,.005*opened))


def split_loaf(stage,loaf):
    crumb=rye_material(True)
    parts=list(loaf.children)
    pivots=[stage.pivot("Половинка "+str(side),(0,0,0),loaf) for side in (-1,1)]
    normal=Vector((.90,-.43,.04)).normalized()
    for original in parts:
        duplicate=original.copy()
        duplicate.data=original.data.copy()
        stage.collection.objects.link(duplicate)
        for side,part,pivot in zip((-1,1),(original,duplicate),pivots):
            part.parent=pivot
            mesh=bmesh.new()
            mesh.from_mesh(part.data)
            pieces=bmesh.ops.bisect_plane(mesh,geom=list(mesh.verts)+list(mesh.edges)+list(mesh.faces),
                plane_co=(0,0,0),plane_no=normal,dist=.000001,clear_outer=side==-1,clear_inner=side==1)
            if original.name.startswith("Низ и корочка"):
                edges=[e for e in pieces["geom_cut"] if isinstance(e,bmesh.types.BMEdge) and e.is_boundary]
                part.data.materials.append(crumb)
                for face in bmesh.ops.holes_fill(mesh,edges=edges)["faces"]:
                    face.material_index=len(part.data.materials)-1
            mesh.to_mesh(part.data)
            mesh.free()
    for side,p in zip((-1,1),pivots):
        for frame in (1,1012,1054,1650):
            p.location=share_offset(side,frame)
            p.keyframe_insert(data_path="location",frame=frame)
