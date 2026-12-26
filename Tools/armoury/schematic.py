"""Patent-style line views of any gun built with kit.py, drawn from its own meshes, so that a sheet can't disagree with the model.

lines(view) gives the outlines and creases of what the camera sees. With cut set, everything in front of that plane is gone, and
`cut` says which part each sawn face belongs to: a ray that starts inside closed metal meets its inside first.
"""
import os, tempfile
import bpy
import numpy as np
from math import radians
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONTS = '/usr/share/fonts/truetype/liberation/LiberationSerif-%s.ttf'
font = lambda s, k='Italic': ImageFont.truetype(FONTS % k, s)


def flat(kind):
    m = bpy.data.materials.new('Draw' + kind); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); new = nt.nodes.new
    e, o, g = new('ShaderNodeEmission'), new('ShaderNodeOutputMaterial'), new('ShaderNodeNewGeometry'); nt.links.new(e.outputs[0], o.inputs[0])
    if kind == 'part':
        i, s, c, d = new('ShaderNodeObjectInfo'), new('ShaderNodeSeparateColor'), new('ShaderNodeCombineColor'), new('ShaderNodeCameraData'); nt.links.new(i.outputs['Color'], s.inputs[0]); nt.links.new(s.outputs[0], c.inputs[0]); nt.links.new(g.outputs['Backfacing'], c.inputs[1])
        k = new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.inputs[1].default_value = 1.0; nt.links.new(d.outputs['View Z Depth'], k.inputs[0]); nt.links.new(k.outputs[0], c.inputs[2]); nt.links.new(c.outputs[0], e.inputs[0])
    else:
        a = new('ShaderNodeVectorMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = a.inputs[2].default_value = (.5, .5, .5); nt.links.new(g.outputs['Normal'], a.inputs[0]); nt.links.new(a.outputs[0], e.inputs[0])
    return m


def lines(look, up, centre, size, px, cut=None, hide=(), crease=.16):
    """look: the way the camera faces. centre (mm), size (mm wide, mm high), px per mm. cut: mm along `look` from the centre where the saw goes.
    Returns the picture's arrays: ink (0 to 1), part (index into names, -1 for paper), sawn (bool), and names."""
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.use_denoising = False; sc.cycles.pixel_filter_type = 'BOX'; sc.cycles.filter_width = .01; sc.cycles.max_bounces = 0
    sc.view_settings.view_transform = 'Raw'; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '16'; sc.render.film_transparent = False
    w = bpy.data.worlds.get('Paper') or bpy.data.worlds.new('Paper'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1); sc.world = w
    names = []
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        o.hide_render = any(o.name == h or (h.endswith('*') and o.name.startswith(h[:-1])) for h in hide); names.append(o.name); o.color = (len(names) / 1000, 0, 0, 1)
    f, u = Vector(look).normalized(), Vector(up).normalized(); r = f.cross(u); c = bpy.data.objects.get('Drawer')
    if not c: c = bpy.data.objects.new('Drawer', bpy.data.cameras.new('Drawer')); sc.collection.objects.link(c)
    back = 1.0; at = Vector(centre) * .001 - f * (.4 if cut is None else .4); c.matrix_world = Matrix((r, u, -f)).transposed().to_4x4(); c.matrix_world.translation = at
    c.data.type = 'ORTHO'; c.data.ortho_scale = max(size) * .001; c.data.clip_start = .001 if cut is None else .4 + cut * .001; c.data.clip_end = 2; sc.camera = c
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = int(size[0] * px), int(size[1] * px), 100; got = []
    for k in ('part', 'way'):
        bpy.context.view_layer.material_override = bpy.data.materials.get('Draw' + k) or flat(k); p = os.path.join(tempfile.mkdtemp(), k + '.png'); sc.render.filepath = p; bpy.ops.render.render(write_still=True); i = bpy.data.images.load(p); i.colorspace_settings.name = 'Non-Color'
        a = np.empty(len(i.pixels), 'f'); i.pixels.foreach_get(a); got.append(a.reshape(i.size[1], i.size[0], 4)[::-1, :, :3].copy()); bpy.data.images.remove(i); os.remove(p)
    bpy.context.view_layer.material_override = None; part = np.rint(got[0][..., 0] * 1000).astype(int) - 1; sawn = (got[0][..., 1] > .5) & (part >= 0) & (cut is not None); z = got[0][..., 2]; way = got[1]
    def step(a, t):
        e = np.zeros(part.shape, bool); a = a if a.ndim == 3 else a[..., None]
        e[:, 1:] |= np.abs(np.diff(a, axis=1)).max(2) > t; e[1:] |= np.abs(np.diff(a, axis=0)).max(2) > t; return e
    way = np.where(sawn[..., None], .5, way); z = np.where(sawn, 0, z)
    return dict(edge=step(part.astype('f'), .5) | step(sawn.astype('f'), .5) | step(z, .0012), crease=step(way, crease), outer=step((part >= 0).astype('f'), .5), part=part, sawn=sawn, names=names)


def fat(mask, n): return np.asarray(Image.fromarray((mask * 255).astype('u1')).filter(ImageFilter.MaxFilter(n)), 'f') / 255 if n > 1 else mask.astype('f')
