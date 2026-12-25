"""Ajusta los retratos de Bex & Bogg (de Dota 2), los iconos hechos con los modelos y el nombre a los tamanos de la interfaz de Deadlock y los compila.
blender -b --factory-startup --python build_ui.py -- <F:/wr-toolchain>"""
import bpy, sys, os, struct, subprocess, numpy as np; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from s2res import VT
tool = sys.argv[sys.argv.index('--')+1]; U = HERE+'/../assets/ui/panorama/images/'; C = tool+'/content/dota_addons/bx_deadlock_build/'; H = 'panorama/images/heroes/'; A = 'panorama/images/hud/abilities/viscous/viscous_'
def load(p): im = bpy.data.images.load(U+p+'.png'); im.colorspace_settings.name = 'Non-Color'; w, h = im.size; return np.array(im.pixels[:], np.float32).reshape(h, w, 4)[::-1]
def fit(a, w, h, top=0.):   # recorta a la proporcion pedida y escala con interpolacion bicubica suave
    q, r = a.shape[:2]; cw = min(r, q*w/h); ch = cw*h/w; x0 = (r-cw)/2; y0 = (q-ch)*top
    def ax(n, o, s, m): c = o+(np.arange(n)+.5)*s/n-.5; i = np.floor(c).astype(int); f = c-i; k = lambda t: np.where(np.abs(t) < 1, 1.5*np.abs(t)**3-2.5*t**2+1, np.where(np.abs(t) < 2, -.5*np.abs(t)**3+2.5*t**2-4*np.abs(t)+2, 0)); return np.clip(i[:, None]+np.arange(-1, 3), 0, m-1), np.stack([k(f+1), k(f), k(f-1), k(f-2)], 1)
    iy, wy = ax(h, y0, ch, q); ix, wx = ax(w, x0, cw, r); t = (a[iy]*wy[:, :, None, None]).sum(1); return np.clip((t[:, ix]*wx[None, :, :, None]).sum(2), 0, 1).astype(np.float32)
VN = 'events/dark_carnival/visual_novel/portraits/'
def crop(p, x, y, w, W, H, gain=1.22):   # recorte en pixeles del dibujo grande: esquina, ancho y tamano final
    a = load(p); h = int(w*H/W); c = np.zeros((h, w, 4), np.float32); q = a[max(y, 0):y+h, x:x+w]; c[max(-y, 0):max(-y, 0)+len(q), :q.shape[1]] = q; k = max(int(w/W/1.5), 1); c = c[:h//k*k, :w//k*k]; al = c[..., 3:]; c = np.dstack([c[..., :3]*al, al]).reshape(h//k, k, w//k, k, 4).mean((1, 3)); r = fit(c, W, H); r[..., :3] = np.clip(r[..., :3]/np.maximum(r[..., 3:], 1e-3), 0, 1)**(1/gain); return r.astype(np.float32)
BO, GR, CZ = VN+'bex_bog/bex_bogg_surprise_png', VN+'bex_bog/bex_grin_png', VN+'bex_crazy/bex_crazy_power_png'
def icon(n): im = bpy.data.images.load(HERE+'/../assets/ui/icons/'+n+'.png'); im.colorspace_settings.name = 'Non-Color'; return np.array(im.pixels[:], np.float32).reshape(137, 137, 4)[::-1]
face = crop(BO, 860, 100, 880, 128, 128)
F = {H+'viscous_card_psd': crop(BO, 590, 60, 1190, 280, 380), H+'viscous_card_gloat_psd': crop(GR, 640, 60, 1190, 280, 380), H+'viscous_card_critical_psd': crop(CZ, 590, 60, 1190, 280, 380), H+'viscous_vertical_psd': crop(BO, 900, 60, 800, 120, 200), H+'viscous_sm_psd': face, H+'viscous_sm_psd_bc2a6d79': face, H+'viscous_mm_psd': crop(BO, 860, 100, 880, 50, 50),
     **{A+n+'_psd': icon(n) for n in ('goo_ball', 'goo_punch', 'goo_sphere', 'restorative_goo')}}
def save(k, a): h, w = a.shape[:2]; os.makedirs(os.path.dirname(C+k), exist_ok=True); im = bpy.data.images.new('x', w, h, alpha=True); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'; im.pixels = a[::-1].ravel(); im.filepath_raw = C+k+'.png'; im.file_format = 'PNG'; im.save(); open(C+k+'.vtex', 'w').write((VT % (k+'.png', 'srgb', 'srgb')).replace('"m_bNoLod" "bool" "0"', '"m_bNoLod" "bool" "1"'))
for k, a in F.items(): save(k, a)
def mips(a, w, h, n):   # del mas chico al mas grande, BGRA de 8 bits, como los guarda el juego
    return b''.join((np.clip(fit(a, max(w >> m, 1), max(h >> m, 1)) if m else a, 0, 1)*255+.5).astype(np.uint8)[..., [2, 1, 0, 3]].tobytes() for m in reversed(range(n)))
def put(k):
    """cambia solo los pixeles del archivo original del juego"""
    f = HERE+'/../assets/ui_src/'+k+'.vtex_c'; x = open(f, 'rb').read(); fs, hv, ver, bo, bc = struct.unpack_from('<IHHII', x)
    for i in range(bc):
        p = 8+bo+12*i
        if x[p:p+4] == b'DATA': w, h, d, fm, n = struct.unpack_from('<HHHBB', x, p+4+struct.unpack_from('<I', x, p+4)[0]+20)
    a = F[k]; assert a.shape[:2] == (h, w), (k, a.shape, w, h); o = f'{tool}/game/dota_addons/bx_deadlock_build/{k}.vtex_c'; os.makedirs(os.path.dirname(o), exist_ok=True)
    if fm != 28: r = subprocess.run([tool+'/game/bin/win64/resourcecompiler.exe', '-f', '-i', os.path.normpath(C+k+'.vtex')], capture_output=True, text=True, errors='replace').stdout; return 'OK: 1 compiled' in r
    b = mips(a, w, h, n); assert len(b) == len(x)-fs, k; open(o, 'wb').write(x[:fs]+b); return True
R = {k: put(k) for k in F}; print('RES imagenes listas', sum(R.values()), 'de', len(F), [k for k in R if not R[k]])

def name(txt, font, W=1883, H=703):
    """el nombre como dibujo vectorial, dentro del archivo de Viscous"""
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = txt; cu.font = bpy.data.fonts.load(font); cu.space_character = .96; o = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(o); c = o.to_curve(bpy.context.evaluated_depsgraph_get()); P = np.array([list(p.co[:2]) for s_ in c.splines for p in (s_.bezier_points if s_.type == 'BEZIER' else s_.points)]); a, b = P.min(0), P.max(0); k = min(W*.97/(b[0]-a[0]), H*.62/(b[1]-a[1])); f = lambda v: '%.2f %.2f' % (W/2+(v[0]-(a[0]+b[0])/2)*k, H/2-(v[1]-(a[1]+b[1])/2)*k); d = ''
    for s_ in c.splines:
        p = s_.bezier_points; d += 'M'+f(p[0].co)
        for i in range(len(p)): q = p[(i+1) % len(p)]; d += 'C'+' '.join(f(v) for v in (p[i].handle_right, q.handle_left, q.co))
        d += 'Z'
    return f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" fill="none" xmlns="http://www.w3.org/2000/svg">\n<path fill-rule="evenodd" clip-rule="evenodd" d="{d}" fill="white"/>\n</svg>\n'
svg = name('Bex & Bogg', 'C:/Windows/Fonts/georgiab.ttf').encode()
for n in ('viscous', 'viscous_localized'):
    k = H+'hero_names/'+n+'.vsvg_c'; x = open(HERE+'/../assets/ui_src/'+k, 'rb').read(); fs, hv, ver, bo, bc = struct.unpack_from('<IHHII', x); p = 8+bo+12*(bc-1); assert x[p:p+4] == b'DATA'; o = p+4+struct.unpack_from('<I', x, p+4)[0]; i = x.index(b'<svg', o); y = bytearray(x[:i]+svg); struct.pack_into('<I', y, p+8, len(y)-o)
    if i > o: print('RES encabezado propio de', i-o, 'bytes:', bytes(x[o:i]).hex())
    struct.pack_into('<I', y, 0, len(y)); g = f'{tool}/game/dota_addons/bx_deadlock_build/{k}'; os.makedirs(os.path.dirname(g), exist_ok=True); open(g, 'wb').write(y); print('RES nombre', n, len(svg))
