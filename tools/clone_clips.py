"""Clona los clips que se suman a los demas (apuntar, inclinarse, golpes) y comprueba que el esqueleto propio tenga los mismos huesos en el mismo orden.
clone_clips.py <pak01_dir.vpk de Deadlock> <F:/wr-toolchain>"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from build_clips import *; from clone_graphs import clone; import struct
pak, tool = sys.argv[1:3]; AG = tool+'/game/dota_addons/bx_deadlock_build/'
def lookup(names):
    b = open(pak, 'rb').read(); p = 28; r = {}
    def z():
        nonlocal p; e = b.index(0, p); s = b[p:e].decode('latin1'); p = e+1; return s
    while (x := z()):
        while (d := z()):
            while (n := z()):
                crc, pre, ar, off, ln, _ = struct.unpack_from('<IHHIIH', b, p); p += 18; f = f'{d}/{n}.{x}'
                if f in names: r[f] = (b[p:p+pre], ar, off, ln)
                p += pre
    return r
if __name__ == '__main__':
    ks = [k for k in PATH if k not in ADD and not full(k)]; SK = 'models/heroes_staging/kelvin_v2/maya/kelvin.vnmskel_c'; L = lookup({PATH[k]+'_c' for k in ks} | {SK}); os.makedirs(HERE+'/../assets/raw_clips', exist_ok=True)
    def get(f): pre, ar, off, ln = L[f]; h = open(pak.replace('_dir', f'_{ar:03d}'), 'rb'); h.seek(off); return pre+h.read(ln)
    open(HERE+'/../assets/raw_clips/kelvin.vnmskel_c', 'wb').write(get(SK))
    for k in ks: f = f'{HERE}/../assets/raw_clips/{k}.vnmclip_c'; open(f, 'wb').write(get(PATH[k]+'_c')); clone(f, AG+new(PATH[k])+'_c')
    # los que se suman llevan un hermano '+non_additive' con la pose completa: va clonado tambien
    N = {PATH[k]+'+non_additive.vnmclip_c' for k in PATH if k not in ADD}; L = lookup(N)
    for f in L: t = HERE+'/../assets/raw_clips/'+f.rsplit('/', 1)[1]; open(t, 'wb').write(get(f)); clone(t, AG+new(f))
    print(len(ks), 'clips clonados y', len(L), 'hermanos')
