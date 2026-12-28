# Dream City Adventure Character - Blender generator
# Run this script inside Blender's Scripting workspace.
# It creates a textured, separated-limb adventure character, a hand-held axe,
# a simple humanoid armature, and exports a GLB beside this script.

import bpy, math, os
from mathutils import Vector

# Clean scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials, bpy.data.armatures):
    pass

def mat(name, color, rough=0.78, metal=0.0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value = (*color, 1)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Metallic"].default_value = metal
    return m

skin = mat("Skin | warm natural", (0.40,0.22,0.13))
hair = mat("Hair | dark brown", (0.055,0.035,0.025))
olive = mat("Jacket | weathered olive", (0.20,0.20,0.105))
leather = mat("Leather | worn brown", (0.16,0.075,0.035))
pants = mat("Trousers | field khaki", (0.22,0.20,0.13))
bootmat = mat("Boot leather", (0.075,0.045,0.028))
solemat = mat("Boot outsole", (0.12,0.085,0.05))
metal = mat("Axe steel", (0.30,0.34,0.35), 0.28, 0.72)
wood = mat("Axe handle | hickory", (0.24,0.12,0.045))
glass = mat("Goggle lenses", (0.035,0.12,0.15), 0.18, 0.25)
red = mat("Scarf | muted red", (0.30,0.045,0.035))
packmat = mat("Backpack canvas", (0.12,0.14,0.075))

# Armature: separate rigid body pieces are bone-parented for reliable posing.
arm_data = bpy.data.armatures.new("Adventure_Rig")
arm = bpy.data.objects.new("Adventure_Rig", arm_data)
bpy.context.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
bones = {}
def eb(name, head, tail, parent=None):
    b = arm_data.edit_bones.new(name)
    b.head, b.tail = head, tail
    if parent: b.parent = bones[parent]
    bones[name] = b
    return b
eb("root",(0,0,0),(0,0,0.15))
eb("pelvis",(0,0,1.0),(0,0,1.25),"root")
eb("spine",(0,0,1.15),(0,0,1.58),"pelvis")
eb("chest",(0,0,1.48),(0,0,1.78),"spine")
eb("neck",(0,0,1.75),(0,0,1.91),"chest")
eb("head",(0,0,1.88),(0,0,2.20),"neck")
for s, x in (("L",-0.19),("R",0.19)):
    eb("thigh."+s,(x,0,1.12),(x,0,0.70),"pelvis")
    eb("shin."+s,(x,0,0.70),(x,0,0.24),"thigh."+s)
    eb("foot."+s,(x,0,0.24),(x,0,0.10),"shin."+s)
for s, x in (("L",-1),("R",1)):
    eb("upper_arm."+s,(x*0.30,0,1.68),(x*0.48,0,1.38),"chest")
    eb("forearm."+s,(x*0.48,0,1.38),(x*0.50,0,1.10),"upper_arm."+s)
    eb("hand."+s,(x*0.50,0,1.10),(x*0.52,0,0.98),"forearm."+s)
bpy.ops.object.mode_set(mode='OBJECT')
arm.show_in_front = True
arm.select_set(False)

def bone_parent(obj, bone):
    obj.parent = arm
    obj.parent_type = 'BONE'
    obj.parent_bone = bone

def smooth(obj):
    if obj.type == 'MESH':
        for p in obj.data.polygons: p.use_smooth = True

def uv(name, loc, scale, material, bone, seg=24, rings=16):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material); smooth(o); bone_parent(o,bone)
    return o

def cube(name, loc, scale, material, bone, bevel=0.035):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    if bevel:
        mod=o.modifiers.new("Soft worn edges","BEVEL"); mod.width=bevel; mod.segments=3
        o.modifiers.new("Weighted corner normals","WEIGHTED_NORMAL")
    bone_parent(o,bone)
    return o

def limb(name, a, b, radius, material, bone, radius2=None):
    a,b=Vector(a),Vector(b); d=b-a
    bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=radius, radius2=radius2 or radius, depth=d.length, location=(a+b)/2)
    o=bpy.context.object; o.name=name; o.rotation_mode='QUATERNION'
    o.rotation_quaternion=d.to_track_quat('Z','Y')
    o.data.materials.append(material); smooth(o); bone_parent(o,bone)
    return o

# Legs: clear gap, individual boots, no floating plate under either foot.
for s,x in (("L",-0.19),("R",0.19)):
    limb("Trousers thigh."+s,(x,0,1.12),(x,0,0.70),0.145,pants,"thigh."+s,0.12)
    uv("Knee."+s,(x,0,0.70),(0.125,0.13,0.13),pants,"thigh."+s)
    limb("Trousers shin."+s,(x,0,0.70),(x,0,0.25),0.105,pants,"shin."+s,0.09)
    # boots are single shaped objects; outsole is a thin strip attached to the boot, not a ground slab
    uv("Boot."+s,(x,0.055,0.17),(0.135,0.235,0.12),bootmat,"foot."+s)
    cube("Boot outsole trim."+s,(x,0.055,0.075),(0.245,0.39,0.035),solemat,"foot."+s,0.018)
    for j in range(3):
        cube("Boot lace."+s+str(j),(x,0.245-j*0.045,0.245),(0.12,0.018,0.018),leather,"foot."+s,0.006)
    cube("Cargo pocket."+s,(x*1.42,-0.01,0.92),(0.13,0.07,0.19),olive,"thigh."+s,0.018)

# Torso, layered vest and jacket
uv("Jacket torso",(0,0,1.52),(0.34,0.22,0.39),olive,"chest")
uv("Leather vest",(0,-0.145,1.52),(0.245,0.075,0.32),leather,"chest")
cube("Belt",(0,-0.015,1.20),(0.62,0.43,0.075),leather,"pelvis",0.025)
cube("Belt buckle",(0,-0.245,1.20),(0.12,0.035,0.09),metal,"pelvis",0.012)
for x in (-0.17,0.17):
    cube("Vest pocket",(x,-0.22,1.59),(0.13,0.035,0.13),leather,"chest",0.015)
    cube("Pocket flap",(x,-0.244,1.66),(0.14,0.025,0.035),olive,"chest",0.008)

# Arms; axe is attached to left hand bone, held in grip.
for s,x in (("L",-1),("R",1)):
    shoulder=(x*0.31,0,1.69); elbow=(x*0.46,-0.015,1.39); wrist=(x*0.50,-0.07,1.10)
    uv("Shoulder pad."+s,shoulder,(0.17,0.19,0.17),olive,"upper_arm."+s)
    limb("Jacket sleeve upper."+s,shoulder,elbow,0.125,olive,"upper_arm."+s,0.105)
    limb("Jacket sleeve fore."+s,elbow,wrist,0.105,olive,"forearm."+s,0.085)
    uv("Glove."+s,(x*0.51,-0.08,1.02),(0.105,0.10,0.12),leather,"hand."+s)
    cube("Sleeve patch."+s,(x*0.46,-0.13,1.48),(0.09,0.025,0.09),leather,"upper_arm."+s,0.01)

# Neck and head
uv("Neck",(0,0,1.83),(0.105,0.11,0.13),skin,"neck")
uv("Head",(0,-0.005,2.04),(0.18,0.16,0.235),skin,"head",32,20)
uv("Hair cap",(0,0.005,2.22),(0.19,0.165,0.09),hair,"head")
uv("Hair back",(0,0.105,2.05),(0.17,0.075,0.20),hair,"head")
for x in (-0.18,0.18):
    uv("Ear",(x,0,2.04),(0.045,0.055,0.07),skin,"head")
for x in (-0.07,0.07):
    uv("Eye",(x,-0.153,2.06),(0.018,0.012,0.025),hair,"head")
uv("Nose",(0,-0.17,2.025),(0.028,0.035,0.045),skin,"head")
# goggles sit on forehead
for x in (-0.075,0.075):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.052, minor_radius=0.012, major_segments=24, minor_segments=8, location=(x,-0.145,2.255), rotation=(math.pi/2,0,0))
    o=bpy.context.object; o.name="Goggle frame"; o.data.materials.append(metal); bone_parent(o,"head")
    uv("Goggle lens",(x,-0.15,2.255),(0.047,0.012,0.047),glass,"head")
cube("Goggle bridge",(0,-0.16,2.255),(0.045,0.025,0.018),metal,"head",0.005)

# Scarf and backpack
uv("Red scarf",(0,-0.015,1.82),(0.20,0.13,0.075),red,"chest")
cube("Backpack body",(0,0.245,1.52),(0.43,0.22,0.55),packmat,"chest",0.07)
cube("Backpack top flap",(0,0.25,1.82),(0.38,0.23,0.12),leather,"chest",0.035)
for x in (-0.16,0.16):
    cube("Pack side pouch",(x,0.37,1.48),(0.12,0.12,0.22),leather,"chest",0.025)
# visible front shoulder straps
for x in (-0.24,0.24):
    limb("Backpack strap",(x, -0.20,1.80),(x*1.25,-0.20,1.25),0.025,leather,"chest")

# Axe: one coherent prop, gripped and bone-parented to left hand.
# Handle lies in hand, blade above it; steel blade has a broad curved-looking profile.
limb("Axe wooden handle",(-0.53,-0.12,0.88),(-0.53,-0.12,1.48),0.035,wood,"hand.L")
uv("Axe pommel",(-0.53,-0.12,0.87),(0.052,0.052,0.052),leather,"hand.L")
cube("Axe steel socket",(-0.53,-0.12,1.46),(0.13,0.09,0.12),metal,"hand.L",0.025)
# Blade geometry with bevels, mounted at top of handle
verts=[(-0.57,-0.17,1.48),(-0.73,-0.17,1.66),(-0.94,-0.17,1.60),(-0.86,-0.17,1.43),
       (-0.57,-0.07,1.48),(-0.73,-0.07,1.66),(-0.94,-0.07,1.60),(-0.86,-0.07,1.43)]
faces=[(0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
me=bpy.data.meshes.new("Axe blade mesh"); me.from_pydata(verts,[],faces); me.materials.append(metal)
blade=bpy.data.objects.new("Axe steel blade",me); bpy.context.collection.objects.link(blade); bone_parent(blade,"hand.L")
bev=blade.modifiers.new("Blade edge bevel","BEVEL"); bev.width=.018; bev.segments=3
blade.modifiers.new("Blade normals","WEIGHTED_NORMAL")

# Simple in-place action placeholders: rig is ready for animation authoring.
# Add a neutral idle action with keyframes on root/spine/head.
bpy.context.view_layer.objects.active=arm
arm.select_set(True)
bpy.ops.object.mode_set(mode='POSE')
for pb in arm.pose.bones: pb.rotation_mode='XYZ'
arm.animation_data_create()
idle=bpy.data.actions.new("Idle")
arm.animation_data.action=idle
for frame,ang in ((1,0),(20,0.025),(40,0)):
    arm.pose.bones["spine"].rotation_euler[0]=ang
    arm.pose.bones["spine"].keyframe_insert(data_path="rotation_euler",frame=frame,group="spine")
scene=bpy.context.scene
scene.frame_start=1; scene.frame_end=40
scene.frame_set(1)
bpy.ops.object.mode_set(mode='OBJECT')
arm.select_set(False)

# Set origin/ground and export GLB
scene.render.fps=30
scene.unit_settings.system='METRIC'
bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True)
for obj in bpy.context.scene.objects:
    if obj.type=='MESH': obj.select_set(True)
bpy.context.view_layer.objects.active=arm

# Export path: same folder as this script; if unsaved, use user's home folder.
blend_path=bpy.data.filepath
folder=os.path.dirname(blend_path) if blend_path else os.path.expanduser("~")
glb_path=os.path.join(folder,"Dream_City_Adventure_Rigged.glb")
bpy.ops.export_scene.gltf(filepath=glb_path, export_format='GLB',
                          use_selection=True, export_animations=True,
                          export_skins=True, export_apply=True)
print("GLB exported:",glb_path)
