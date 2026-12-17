# ---------------- ground, water, hill, light ----------------
def grid(size, sub, loc, fn):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=sub, y_subdivisions=sub, size=size, location=loc); g = bpy.context.object
    for v in g.data.vertices: v.co.z = fn(v.co.x + loc[0], v.co.y + loc[1])
    for p in g.data.polygons: p.use_smooth = True
    return g
g = grid(GSIZE, GSUB if 'GSUB' in globals() else 240, GLOC, land); g.data.materials.append(MATS['M_Snow'])
if 'POST' in globals(): POST(g)
ca = g.data.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
for d in ca.data: d.color = (1, 1, 1, 1)
wp = bpy.data.materials.new('Water'); wp.use_nodes = True; wb = wp.node_tree.nodes['Principled BSDF']
wb.inputs['Base Color'].default_value = (.012, .03, .04, 1); wb.inputs['Roughness'].default_value = .05
wn = wp.node_tree.nodes.new('ShaderNodeTexNoise'); wn.inputs['Scale'].default_value = 2; bp_ = wp.node_tree.nodes.new('ShaderNodeBump'); bp_.inputs['Strength'].default_value = .06
wp.node_tree.links.new(wn.outputs['Fac'], bp_.inputs['Height']); wp.node_tree.links.new(bp_.outputs['Normal'], wb.inputs['Normal'])
if WATER_Z is not None: bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, -150, WATER_Z)); bpy.context.object.data.materials.append(wp)
w = bpy.data.worlds.new('w'); w.use_nodes = True; bg = w.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (.5, .58, .72, 1); bg.inputs['Strength'].default_value = .8; sc.world = w
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.2; sun.angle = radians(6); sun.color = (1.0, .9, .78)
so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so); so.rotation_euler = (radians(58), radians(8), radians(-125))
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
def shot(name, loc, look, lens, res):
    cam = bpy.data.cameras.new(name)
    if lens < 0: cam.type = 'ORTHO'; cam.ortho_scale = -lens
    else: cam.lens = lens
    co = bpy.data.objects.new(name, cam); sc.collection.objects.link(co); sc.camera = co
    co.location = loc; co.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    for o in coll.objects:
        if 'cutaway' in name and o.name.startswith('CUT_'): o.hide_render = True
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(co)
json.dump(LAYOUT, open(os.path.join(OUT, NAME + '_layout.json'), 'w'), indent=0)
print('pieces', len(LAYOUT), 'unique', len(LIB), flush=True)
for nm, loc, look, lens, res in SHOTS:
    if WHICH in ('all', nm.split('_')[-1]): shot(NAME + '_' + nm, loc, look, lens, res)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, NAME + '.blend'))
