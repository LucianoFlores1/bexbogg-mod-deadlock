"""Material de los tentaculos de la bola: un material de cable de Valve con las rutas (de igual largo) y los valores cambiados.
build_cable.py <F:/wr-toolchain>"""
import sys, os, struct, subprocess, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); from s2res import *
import s2res
def pad(p, like): assert len(p) <= len(like); return (p+'_'*(len(like)-len(p))).encode()
O = {'m': b'materials/particle/abilities/fathom/fathom_ult_cable', 'c': b'models/street/street_curb_01/steel_cable_color_png_3bd4f378', 'n': b'materials/megascans/three_strand_manila_rope_1_m_ulztacqs/three_strand_manila_rope_1_m_ulztacqs_normal_tga_8172be7d'}
N = {'m': pad('models/bexbogg/bx_cable', O['m']), 'c': pad('models/bexbogg/bx_cable_color', O['c']), 'n': pad('models/bexbogg/bx_cable_normal', O['n'])}; MAT = N['m'].decode()+'.vmat'
VAL = {.661: .36, .25: .12, 3.: 1.6}   # rugosidad (mojado), brillo propio, relieve
def data(b):
    """KV3 v4 con LZ4, un solo bufer"""
    assert b[:4] == b'\x043VK' and struct.unpack_from('<I', b, 20)[0] == 1; n1, n4, n8, nt = struct.unpack_from('<4I', b, 28); u, c = struct.unpack_from('<2I', b, 52-4); d = lz4d(b[72:72+c], u)
    for k in O:
        i = d.find(O[k]); assert i >= 0 and d.find(O[k], i+1) < 0, k; d[i:i+len(O[k])] = N[k]
    p = n1; p += -p % 4; p += 4*n4; p += -p % 8; done = []
    for i in range(p, p+8*n8, 8):
        v = struct.unpack_from('<d', d, i)[0]
        for a, w in VAL.items():
            if abs(a-v) < 1e-6: struct.pack_into('<d', d, i, w); done.append((a, w))
    t = d.rfind(b'\0', 0, len(d)-4)+1; z = d[t:]; i = z.index(18); assert z.count(18) == 1 and len(done) == 3, (z.hex(), done); d[t+i] = 17   # metal 1 -> 0
    o = lz4c(d); h = bytearray(b[:72]); struct.pack_into('<I', h, 52, len(o)); return bytes(h)+o+b[72+c:]
def refs(b):
    b = bytearray(b)
    for k in 'cn':
        a, w = O[k]+b'.vtex', N[k]+b'.vtex'; i = b.find(struct.pack('<Q', mm64(a))); assert i >= 0; b[i:i+8] = struct.pack('<Q', mm64(w)); j = b.find(a); assert j >= 0; b[j:j+len(a)] = w
    return bytes(b)
if __name__ == '__main__':
    tool = sys.argv[1]; AD = '/dota_addons/bx_deadlock_build/'; C, G = tool+'/content'+AD, tool+'/game'+AD; os.makedirs(C+'models/bexbogg', exist_ok=True)
    for k, s in (('c', 'srgb'), ('n', 'linear')):
        n = N[k].decode(); shutil.copy(f'{HERE}/../assets/tex/cable_{k}.png', C+n+'.png'); open(C+n+'.vtex', 'w').write(VT % (n+'.png', s, s)); r = subprocess.run([tool+'/game/bin/win64/resourcecompiler.exe', '-f', '-i', os.path.normpath(C+n+'.vtex')], capture_output=True, text=True, errors='replace').stdout; assert '1 compiled, 0 failed' in r, r[-600:]
    s2res.kv = lambda b, fn: data(b); open(G+MAT+'_c', 'wb').write(res(HERE+'/../assets/fx/tpl/fathom_ult_cable.vmat_c', None, refs)); print(MAT, os.path.getsize(G+MAT+'_c'))
