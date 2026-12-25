"""Piel de los tentaculos de la bola (corre dentro de Blender): recorte de la piel del tentaculo de Bex, espejado para que repita sin costura, y el relieve que usa Dota.
blender -b --python cable_tex.py -- <assets>"""
import bpy, sys, numpy as np
A = sys.argv[sys.argv.index('--')+1]
def load(p):
    im = bpy.data.images.load(p); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; a = np.empty(w*h*4, np.float32); im.pixels.foreach_get(a); return a.reshape(h, w, 4)[::-1, :, :3].copy()
def save(a, p):
    h, w = a.shape[:2]; im = bpy.data.images.new('o', w, h, alpha=False); im.colorspace_settings.name = 'Non-Color'; b = np.ones((h, w, 4), np.float32); b[..., :3] = np.clip(a, 0, 1); im.pixels.foreach_set(b[::-1].ravel()); im.filepath_raw = p; im.file_format = 'PNG'; im.save(); print('IMG', p[-20:], a.shape, (a.mean((0, 1))*255).round())
c = load(A+'/tex/tend_c.png'); k = c.shape[0]/512
y0, y1, x0, x1 = [int(v*k) for v in (92, 152, 180, 436)]; c = c[y0:y1, x0:x1]
iy = np.linspace(0, c.shape[0]-1, 256).round().astype(int); ix = np.linspace(0, c.shape[1]-1, 512).round().astype(int); c = c[iy][:, ix]
g = c.mean((0, 1)); c = g+(c-g)*1.25; c = np.concatenate([c, c[:, ::-1]], 1); c = np.concatenate([c, c[::-1]], 0); save(c, A+'/tex/cable_c.png')
n = load(A+'/png/blob_monster/blob_tendril_normal_psd_13a71612.png'); n = (n[::2, ::2]+n[1::2, ::2]+n[::2, 1::2]+n[1::2, 1::2])/4; save(n, A+'/tex/cable_n.png')
