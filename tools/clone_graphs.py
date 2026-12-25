"""Clona los grafos de animacion que usa Viscous (que apuntan a los clips de Kelvin) bajo un nombre propio, para no tocar a Kelvin.
Solo cambia rutas por otras de igual largo y recalcula sus identificadores. clone_graphs.py <grafos extraidos> <salida>"""
import sys, os, re, struct, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from s2res import *
def new(p): return p.replace(b'kelvin', b'bexbgg').replace(b'viscous', b'bexbogg') if isinstance(p, bytes) else new(p.encode()).decode()
REF = re.compile(rb'[\w/\.\+]+\.vnm(?:clip|skel|graph)[\w\+\.]*')
def clone(src, dst):
    n = [0, 0]; ids = {}
    def rr(b):
        b = bytearray(b); off, cnt = struct.unpack_from('<II', b, 0); base = off
        for i in range(cnt):
            p = base+16*i; h, o = struct.unpack_from('<QQ', b, p); q = p+8+o; e = b.index(0, q); nm = bytes(b[q:e]); assert mm64(nm) == h, (nm, hex(h)); m = new(nm); assert len(m) == len(nm); b[q:e] = m; struct.pack_into('<Q', b, p, mm64(m)); ids[struct.pack('<Q', h)] = struct.pack('<Q', mm64(m)); n[0] += 1
        return bytes(b)
    def fn(b):
        for m in list(REF.finditer(bytes(b))): b[m.start():m.end()] = new(m.group(0)); n[1] += 1
        for a, c in ids.items():
            i = b.find(a)
            if i >= 0: print('  id en DATA', src)
    d = res(src, fn, rr); assert REF.search(d) is None or b'kelvin' not in b' '.join(REF.findall(d)); os.makedirs(os.path.dirname(dst), exist_ok=True); open(dst, 'wb').write(d); return n
if __name__ == '__main__':
    R, O = sys.argv[1:3]; J = json.load(open(R+'/../graph_v1.json')); t = [0, 0]
    for g in J['g']: a = clone(f'{R}/{g}_c', f'{O}/{new(g)}_c'); t = [t[0]+a[0], t[1]+a[1]]
    print(len(J['g']), 'grafos; rutas en la tabla', t[0], 'y en los datos', t[1])
