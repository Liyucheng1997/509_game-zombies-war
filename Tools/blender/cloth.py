"""Cloth solver step: garments fall on a body in the rest pose, wrinkle, and get a thickness."""
import bpy, sys, numpy as np
src, dst = sys.argv[sys.argv.index('--') + 1:]; d = np.load(src, allow_pickle=True); out = {}
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; F = int(d['frames'])
def mesh(name, v, t, uv=None):
    m = bpy.data.meshes.new(name); m.from_pydata(v.tolist(), [], t.tolist()); 
    if uv is not None: l = m.uv_layers.new(name='UV'); l.data.foreach_set('uv', uv.reshape(-1, 2).astype('f4').ravel())
    m.validate(); o = bpy.data.objects.new(name, m); sc.collection.objects.link(o); m.polygons.foreach_set('use_smooth', [True] * len(m.polygons)); return o
S = 1.0
body = mesh('body', d['body_v'], d['body_t']); dm = body.modifiers.new('dec', 'DECIMATE'); dm.ratio = .16; bpy.context.view_layer.objects.active = body; bpy.ops.object.modifier_apply(modifier='dec'); c = body.modifiers.new('col', 'COLLISION'); body.collision.thickness_outer = .0035; body.collision.cloth_friction = 12
for i in range(int(d['n'])):
    if f'v{i}' not in d.files: continue
    v = d[f'v{i}']; o = mesh(f'g{i}', v, d[f't{i}'], d[f'uv{i}']); g = o.vertex_groups.new(name='pin'); p = d[f'p{i}']
    for w in np.unique(np.round(p, 1)):
        if w > 0: g.add(np.where(np.round(p, 1) == w)[0].tolist(), float(w), 'REPLACE')
    if len(d[f't{i}']) < 26000: s = o.modifiers.new('sub', 'SUBSURF'); s.subdivision_type = 'SIMPLE'; s.levels = s.render_levels = 1; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='sub')
    rest = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', rest); m = o.modifiers.new('cloth', 'CLOTH'); q = m.settings; k = str(d[f'k{i}']); heavy = k in ('denim', 'canvas')
    q.quality = 7; q.mass = .45 if heavy else .25; q.air_damping = 1.5; st = 30 if heavy else 14; q.tension_stiffness = q.compression_stiffness = q.shear_stiffness = st; q.bending_model = 'ANGULAR'; q.bending_stiffness = 4.0 if heavy else .35; q.tension_damping = q.compression_damping = q.shear_damping = 12; q.bending_damping = .6; q.shrink_min = float(d[f's{i}']); q.vertex_group_mass = 'pin'; q.pin_stiffness = 1.0
    cs = m.collision_settings; cs.collision_quality = 3; cs.distance_min = .0035; cs.use_self_collision = False; m.point_cache.frame_start = 1; m.point_cache.frame_end = F; sc.frame_start = 1; sc.frame_end = F
    for f in range(1, F + 1): sc.frame_set(f)
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); em = e.to_mesh(); n = len(em.vertices); a = np.empty(n * 3); em.vertices.foreach_get('co', a); a = a.reshape(-1, 3); T = np.empty(len(em.polygons) * 3, int) if all(len(x.vertices) == 3 for x in em.polygons) else None
    em.calc_loop_triangles(); T = np.array([t.vertices[:] for t in em.loop_triangles]); lp = np.array([t.loops[:] for t in em.loop_triangles]); uv = np.empty(len(em.loops) * 2); em.uv_layers[0].data.foreach_get('uv', uv); out[f'v{i}'] = a; out[f't{i}'] = T; out[f'uv{i}'] = uv.reshape(-1, 2)[lp]; out[f'r{i}'] = rest.reshape(-1, 3); print('CLOTH', i, n, len(T), 'moved', float(np.abs(a - rest.reshape(-1, 3)).max()), flush=True)
    # outer layers collide with this one as well
    bpy.data.objects.remove(o); o2 = mesh(f'c{i}', a, T); dm = o2.modifiers.new('dec', 'DECIMATE'); dm.ratio = .2; bpy.context.view_layer.objects.active = o2; bpy.ops.object.modifier_apply(modifier='dec'); o2.modifiers.new('col', 'COLLISION'); o2.collision.thickness_outer = .003; o2.collision.cloth_friction = 10
np.savez(dst, **out)
