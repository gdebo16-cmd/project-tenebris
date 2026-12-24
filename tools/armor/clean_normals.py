"""Repair shading normals on the game meshes.
Copying normals from the dense mesh can pick up a neighbouring plate or the inside of the same plate, which shows as a dark nick.
Any corner that points too far from its own surface gets the surface's own smooth normal instead."""
import numpy as np


def clean_normals(ob, limit=38.0, crease=50.0):
    me = ob.data; nl, nf, nv = len(me.loops), len(me.polygons), len(me.vertices)
    cn = np.empty(nl * 3, 'f'); me.corner_normals.foreach_get('vector', cn); cn = cn.reshape(-1, 3).copy()
    vi = np.empty(nl, 'i'); me.loops.foreach_get('vertex_index', vi)
    fn = np.empty(nf * 3, 'f'); me.polygons.foreach_get('normal', fn); fn = fn.reshape(-1, 3)
    ar = np.empty(nf, 'f'); me.polygons.foreach_get('area', ar)
    tot = np.empty(nf, 'i'); me.polygons.foreach_get('loop_total', tot); lf = np.repeat(np.arange(nf), tot)      # face of each corner
    order = np.argsort(vi, kind='stable'); start = np.searchsorted(vi[order], np.arange(nv + 1)); own = cn.copy(); cc = np.cos(np.radians(crease))
    for v in range(nv):
        ls = order[start[v]:start[v + 1]]
        if not len(ls): continue
        F = fn[lf[ls]]; w = (F @ F.T > cc) * ar[lf[ls]][None, :]; own[ls] = w @ F + F * 1e-12
    own /= np.maximum(np.linalg.norm(own, axis=1, keepdims=True), 1e-20)
    bad = (cn * own).sum(1) < np.cos(np.radians(limit)); cn[bad] = own[bad]
    me.normals_split_custom_set(cn.tolist()); me.update()
    return int(bad.sum()), nl
