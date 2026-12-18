#!/usr/bin/env python3
"""Erzeugt models/police.b3d aus models/police.obj (Geometrie + UVs) plus
Skelett-Animation (Idle + Gehen) im B3D-Format (Blitz3D, wie bei den
meisten Minetest-Mobs-Mods).

Konventionen (aus irr/src/CB3DMeshFileLoader.cpp + SkinnedMesh.cpp):
- Frames in der Datei sind 1-basiert; Engine-Frame = Datei-Frame - 1.
- KEYS-Flags: 1=Position, 2=Skalierung, 4=Rotation; Rotation als (w,x,y,z).
- Keys ERSETZEN die jeweilige Komponente der Bind-Pose-Node-Transform.
- BONE-Vertex-IDs sind relativ zum VRTS-Start des letzten MESH-Chunks.
- OBJ-Loader flippt V (1-v), B3D nicht -> v_b3d = 1 - v_obj.
- Einheiten: 1px = 0.625 Einheiten, 10 Einheiten = 1 Node (BS=10).
"""
import struct, sys, math

P = 0.625  # 1px in Einheiten

# ---- OBJ parsen -----------------------------------------------------------
def parse_obj(path):
    verts, uvs, faces = [], [], []
    for line in open(path):
        parts = line.split()
        if not parts:
            continue
        if parts[0] == 'v':
            verts.append(tuple(float(x) for x in parts[1:4]))
        elif parts[0] == 'vt':
            uvs.append((float(parts[1]), float(parts[2])))
        elif parts[0] == 'f':
            corner = []
            for tok in parts[1:]:
                vi, ti = tok.split('/')[:2]
                corner.append((int(vi) - 1, int(ti) - 1))
            if len(corner) == 4:
                faces.append([corner[0], corner[1], corner[2]])
                faces.append([corner[0], corner[2], corner[3]])
            else:
                faces.append(corner)
    return verts, uvs, faces

# ---- Bone-Zuordnung: 8 Verts pro Box, Reihenfolge im OBJ ------------------
BOX_BONES = ['head', 'body', 'arm_l', 'arm_r', 'leg_l', 'leg_r']
def bone_of(vi):
    return BOX_BONES[vi // 8]

def quat_axis(axis, angle):
    """Quaternion (w,x,y,z) fuer Rechtsdrehung um Achse."""
    h = angle / 2.0
    s = math.sin(h)
    c = math.cos(h)
    return (c, axis[0]*s, axis[1]*s, axis[2]*s)

X = (1, 0, 0); Y = (0, 1, 0)
ID = (1.0, 0.0, 0.0, 0.0)

# Bind-Pose-Pivots (relativ zum Elternknoten), in Einheiten
PIVOT = {   # in Einheiten (1px = 0.625)
    'body':  (0.0, 7.5, 0.0),
    'head':  (0.0, 7.5, 0.0),      # rel. body -> global 15 Einheiten (24px)
    'arm_l': (-3.75, 6.25, 0.0),   # Schulter 2px unter Torsokante (22px)
    'arm_r': (3.75, 6.25, 0.0),
    'leg_l': (-1.25, 7.5, 0.0),    # Huefte (12px)
    'leg_r': (1.25, 7.5, 0.0),
}

# Keyframes pro Bone: (Datei-Frame, KFlags, Position|None, Rotation|None)
# Engine-Frames: Datei-1. Idle = Engine 0..24, Walk = Engine 24..72.
def key(frame, pos=None, rot=None):
    flags = (1 if pos is not None else 0) | (4 if rot is not None else 0)
    return (frame, flags, pos, rot)

IDLE_BOB = (0.0, 7.42, 0.0)
BIND_BODY = (0.0, 7.5, 0.0)
WALK_BOB = (0.0, 7.38, 0.0)
LEG = 0.6    # Beinschwung (rad)
ARM = 0.45   # Armschwung (rad)
ARM_IDLE = 0.06
HEAD_YAW = 0.25

KEYS = {
    'body': [
        key(1,  pos=BIND_BODY, rot=ID),
        key(13, pos=IDLE_BOB,  rot=ID),
        key(25, pos=BIND_BODY, rot=ID),
        key(37, pos=WALK_BOB,  rot=ID),
        key(49, pos=BIND_BODY, rot=ID),
        key(61, pos=WALK_BOB,  rot=ID),
        key(73, pos=BIND_BODY, rot=ID),
    ],
    'head': [
        key(1,  rot=ID),
        key(9,  rot=quat_axis(Y,  HEAD_YAW)),
        key(17, rot=quat_axis(Y, -HEAD_YAW)),
        key(25, rot=ID),
    ],
    'arm_l': [
        key(1,  rot=ID),
        key(13, rot=quat_axis(X,  ARM_IDLE)),
        key(25, rot=ID),
        key(37, rot=quat_axis(X,  ARM)),
        key(49, rot=ID),
        key(61, rot=quat_axis(X, -ARM)),
        key(73, rot=ID),
    ],
    'arm_r': [
        key(1,  rot=ID),
        key(13, rot=quat_axis(X, -ARM_IDLE)),
        key(25, rot=ID),
        key(37, rot=quat_axis(X, -ARM)),
        key(49, rot=ID),
        key(61, rot=quat_axis(X,  ARM)),
        key(73, rot=ID),
    ],
    'leg_l': [
        key(25, rot=ID),
        key(37, rot=quat_axis(X, -LEG)),
        key(49, rot=ID),
        key(61, rot=quat_axis(X,  LEG)),
        key(73, rot=ID),
    ],
    'leg_r': [
        key(25, rot=ID),
        key(37, rot=quat_axis(X,  LEG)),
        key(49, rot=ID),
        key(61, rot=quat_axis(X, -LEG)),
        key(73, rot=ID),
    ],
}

# ---- Chunk-Writer ---------------------------------------------------------
def chunk(tag, payload):
    return tag.encode('ascii') + struct.pack('<I', len(payload)) + payload

def bstr(s):
    return s.encode('ascii') + b'\0'

def f3(v):
    return struct.pack('<3f', *v)

def f4(v):
    return struct.pack('<4f', *v)

def build(verts, uvs, faces):
    # B3D-Vertexliste: ein Vertex pro OBJ-Face-Ecke (pos + uv, V geflippt)
    bverts = []       # (pos, uv)
    vbone = []        # Bone-Name je Vertex
    tris = []
    for face in faces:
        tri = []
        for vi, ti in face:
            pos = verts[vi]
            u, v = uvs[ti]
            tri.append(len(bverts))
            bverts.append((pos, (u, 1.0 - v)))
            vbone.append(bone_of(vi))
        tris.append(tuple(tri))

    bones = {}
    for i, b in enumerate(vbone):
        bones.setdefault(b, []).append(i)

    # TEXS: name, flags, blend, Xpos, Ypos, Xscale, Yscale, Angle
    texs = bstr('police_skin.png') + struct.pack('<2i', 1, 0) + \
        struct.pack('<5f', 0, 0, 1, 1, 0)

    # BRUS: n_texs, name, rgba, shininess, blend, fx, texture_ids
    brus = struct.pack('<i', 1) + bstr('police_skin') + \
        struct.pack('<5f', 1, 1, 1, 1, 0) + struct.pack('<2i', 0, 0) + \
        struct.pack('<i', 0)

    vrts = struct.pack('<3i', 0, 1, 2)
    for pos, uv in bverts:
        vrts += f3(pos) + struct.pack('<2f', *uv)

    tris_c = struct.pack('<i', 0)
    for t in tris:
        tris_c += struct.pack('<3i', *t)

    mesh = chunk('MESH', struct.pack('<i', -1) + chunk('VRTS', vrts) +
                 chunk('TRIS', tris_c))

    def keys_chunk(bone):
        # Luantis B3D-Loader kennt keine per-Key-Flags: Die KEYS-Flags gelten
        # fuer alle Keys im Chunk, jeder Key ist frame + Daten.
        common = 0
        for _, kflags, _, _ in KEYS[bone]:
            common |= kflags
        data = struct.pack('<i', common)
        for frame, kflags, pos, rot in KEYS[bone]:
            data += struct.pack('<i', frame)
            if kflags & 1:
                data += f3(pos)
            if kflags & 4:
                data += f4(rot)
        return chunk('KEYS', data)

    def bone_node(name, parent_rel_pivot, children_data):
        payload = bstr(name) + f3(parent_rel_pivot) + f3((1, 1, 1)) + f4(ID)
        payload += chunk('BONE', b''.join(
            struct.pack('<if', i, 1.0) for i in bones[name]))
        payload += keys_chunk(name)
        payload += children_data
        return chunk('NODE', payload)

    head_n = bone_node('head', PIVOT['head'], b'')
    arm_l_n = bone_node('arm_l', PIVOT['arm_l'], b'')
    arm_r_n = bone_node('arm_r', PIVOT['arm_r'], b'')
    body_n = bone_node('body', PIVOT['body'], head_n + arm_l_n + arm_r_n)
    leg_l_n = bone_node('leg_l', PIVOT['leg_l'], b'')
    leg_r_n = bone_node('leg_r', PIVOT['leg_r'], b'')

    anim = chunk('ANIM', struct.pack('<2if', 0, 73, 20.0))

    root = bstr('police') + f3((0, 0, 0)) + f3((1, 1, 1)) + f4(ID)
    root += anim + mesh + body_n + leg_l_n + leg_r_n
    root_c = chunk('NODE', root)

    # BB3D ist selbst ein Chunk: Tag + Laenge (Version + Sub-Chunks) + Version.
    body = struct.pack('<i', 1) + chunk('TEXS', texs) + chunk('BRUS', brus) + root_c
    return b'BB3D' + struct.pack('<I', len(body)) + body

if __name__ == '__main__':
    obj_path, out_path = sys.argv[1], sys.argv[2]
    verts, uvs, faces = parse_obj(obj_path)
    data = build(verts, uvs, faces)
    open(out_path, 'wb').write(data)
    print('geschrieben:', out_path, len(data), 'Bytes')
