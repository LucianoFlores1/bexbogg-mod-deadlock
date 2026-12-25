"""Texturas de Bex & Bogg para Deadlock: color, relieve hemi-octaedrico + rugosidad, brillo propio y tono de sombra.
blender -b --factory-startup --python build_textures.py -- <png de Dota> <salida> <parte>"""
import sys, os, glob; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np, texlib as X; from texlib import *
D, O, part = sys.argv[sys.argv.index('--')+1:][:3]; D, O = os.path.abspath(D), os.path.abspath(O); X.O = O; os.makedirs(O, exist_ok=True)
B, M1, M2, SUB = {'head': ('bex_head', 'selfillummask_psd_1feba3c6', 'specmask', ''), 'body': ('bex_body', 'metalnessmask', 'specmask', ''), 'hair': ('bex_hat_and_hair', 'metalnessmask', 'specmask', ''), 'lowr': ('bex_body_lwr', '_metalnessmask', 'specmask', ''), 'caul': ('cauldron', 'metalnessmask', 'specmask', 'bogg/'), 'bogg': ('bogg', 'detailmask', 'specmask_psd_572986e5', 'bogg/'), 'blob': ('bloblet', 'detailmask', 'specmask', 'bogg/'), 'tend': ('bex_tendril', 'selfillummask', 'specmask', 'tendril/'), 'ball': ('bog_ball', 'detailmask_psd_63788996', 'specmask', 'blob_monster/')}[part]
COL = {'bogg': 'color_psd_3317c6fc', 'ball': 'color_psd_31af52ab', 'head': 'color_psd_23a5a0df'}.get(part, 'color_psd')
def find(k): r = sorted(f for f in glob.glob(f'{D}/{SUB}**/{B}_{k}*.png', recursive=True)); assert r, (B, k); return r[0]
def rgba(p):
    im = bpy.data.images.load(p); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; w, h = im.size; a = np.empty(w*h*4, np.float32); im.pixels.foreach_get(a); return a.reshape(h, w, 4)[::-1].copy()
def fit(a, H):
    while a.shape[0] < H: a = up(a, 2)
    return a if a.shape[0] == H else down(a, a.shape[0]//H)
def sm(a, lo, hi): t = np.clip((a-lo)/(hi-lo), 0, 1); return t*t*(3-2*t)
def save4(a, al, n):
    h, w = a.shape[:2]; im = bpy.data.images.new(n, w, h, alpha=True); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; b = np.empty((h, w, 4), np.float32); b[..., :3] = np.clip(a, 0, 1); b[..., 3] = np.clip(al, 0, 1); im.pixels.foreach_set(b[::-1].ravel()); im.filepath_raw = O+'/'+n+'.png'; im.file_format = 'PNG'; im.save()
c0 = load(find(COL)); H = max(1024, c0.shape[0])
while c0.shape[0] < H: X.S = 2; c0 = X.enlarge(c0)
c = c0; n = fit(load(find('normal'))*2-1, H); n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6); m1 = np.clip(fit(rgba(find(M1)), H), 0, 1); m2 = np.clip(fit(rgba(find(M2)), H), 0, 1); L = c@LUM
sg = 1   # la prueba de relieve da lo mismo en casi todas; el resto era ruido del pelo
flesh = part in ('bogg', 'blob', 'tend', 'ball'); ill, met, spec = m1[..., 3], m1[..., 2], m2[..., 0]; sat = (c.max(2)-c.min(2))/np.maximum(c.max(2), .02)
hp = L-blur(L[..., None], 3)[..., 0]; gy, gx = np.gradient(hp*(.9 if flesh else .5)); m = np.dstack([n[..., 0]-gx*2, n[..., 1]+sg*gy*2, np.maximum(n[..., 2], .05)]); m /= np.linalg.norm(m, axis=2, keepdims=True)
rough = np.clip((.42 if flesh else .80)-(.22 if flesh else .38)*spec-hp*.4-(.12*met if part == 'caul' else 0), .16, .95); X.FLIP = sg; X.save(X.enc(m, rough), part+'_n')
k = np.power(np.clip(c, 0, 1), .90); Lk = (k@LUM)[..., None]; k = Lk+(k-Lk)*(1.18 if flesh else 1.08)
metal = np.clip(met*{'caul': .75}.get(part, .35), 0, 1) if not flesh else L*0; save4(k, metal, part+'_c'); Lk = (k@LUM)[..., None]
X.save(np.clip((Lk+(k-Lk)*1.3)*np.array([.55, .52, .66] if not flesh else [.62, .50, .60], np.float32), 0, 1), part+'_t'); X.save(np.dstack([np.clip(1-np.maximum(-hp, 0)*3, .5, 1)]*3), part+'_a')
lime = sm(c[..., 1]-c[..., 2], .14, .34)*sm(L, .22, .5); rune = sm(c[..., 0]-c[..., 2], .15, .35)*sm(c[..., 0]-c[..., 1], .06, .2)
e = {'head': ill, 'body': lime*.16, 'hair': lime*.12, 'lowr': lime*.10, 'caul': np.maximum(rune, 0), 'bogg': lime*.42, 'blob': lime*.5+.05, 'tend': np.maximum(ill*.35, lime*.35), 'ball': np.maximum(ill*.0, lime*.42)}[part]
X.save(np.dstack([np.clip(e, 0, 1)]*3), part+'_e'); f = lambda a: a.reshape(-1, 4).mean(0).round(2).tolist(); print('RES', part, H, 'signo', sg, 'brillo', round(float(e.mean()), 3), 'metal', round(float(metal.mean()), 2), 'rug', round(float(rough.mean()), 2), 'm1', f(m1), 'm2', f(m2))
