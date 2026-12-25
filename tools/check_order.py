"""Que en linea se vea bien: el servidor manda las animaciones como numeros de una tabla que cada maquina arma recorriendo los grafos. Compara la tabla de los originales con la de los nuestros.
check_order.py <carpeta con los grafos originales> <build/graphs> <Source2Viewer-CLI.exe>"""
import sys, os, re, json; H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from s2res import mm64; import subprocess, functools; from concurrent.futures import ThreadPoolExecutor
A, B, VR = sys.argv[1:4]; M = json.load(open(H+'/../assets/nombres.json')); U = (1 << 64)-1; SK = 'models/heroes_staging/kelvin_v2/maya/kelvin.vnmskel'
def fin(x): x = ((x >> 33) ^ x)*0xff51afd7ed558ccd & U; x = ((x >> 33) ^ x)*0xc4ceb9fe1a85ec53 & U; return (x >> 33) ^ x
def index(d): return {os.path.relpath(os.path.join(p, f), d).replace('\\', '/')[:-2].lower(): os.path.join(p, f) for p, _, F in os.walk(d) for f in F if f.endswith('.vnmgraph_c')}
IA, IB = index(A), index(B)
@functools.lru_cache(None)
def dump(p): t = subprocess.run([VR, '-i', p, '-b', 'DATA'], capture_output=True, text=True, encoding='utf8', errors='replace').stdout; i = t.index('m_resources ='); return re.findall(r'"([^"]+)"', t[i:t.index(']', i)]), re.findall(r'"([^"]+\.vnmskel)"', t)
def read(I, g, own): own.add(g); r, k = dump(I[g]); return [x.lower() for x in r], {x.lower() for x in k}
back = {v: k for k, v in M.items()}
with ThreadPoolExecutor(8) as ex: list(ex.map(dump, [*IB.values(), *[IA[back.get(k, k)] for k in IB]]))
def walk(g, get, out, own, sk):
    r, k = get(g, own); sk |= k
    for x in r:
        if x not in out: out[x] = len(out)
        if x.endswith('.vnmgraph'): walk(x, get, out, own, sk)
new = lambda n: M.get(n, n); bad = 0
for root in ('hero.vnmgraph+viscous_v1', 'hero_ui.vnmgraph+viscous_v1'):
    root = next(k for k in IB if k.endswith('/'+root+'.vnmgraph')); a, b = {}, {}; oa, ob, ka, kb = set(), set(), set(), set(); walk(root, lambda g, o: read(IA, g, o), a, oa, ka); walk(root, lambda g, o: read(IB if g in IB else IA, g, o), b, ob, kb)
    la, lb = list(a), list(b); same = [new(x) for x in la] == lb; hs = [(x, y) for x, y in zip(la, lb) if (fin(mm64(x.encode())) ^ fin(mm64(y.encode()))) & 0xfff]
    def table(L):   # orden de recorrido de la tabla: por casillero, y dentro de cada uno por llegada
        n = 1
        while n < len(L)*2: n *= 2
        return sorted(range(len(L)), key=lambda i: (fin(mm64(L[i].encode())) & (n-1), i))
    t = table(la) == table(lb); bad += (not same)+bool(hs)+(not t)+(kb != {SK} and kb != ka)
    print(root.split('/')[-1], len(la), 'recursos; mismo recorrido', same, '; casilleros distintos', len(hs), '; misma tabla', t, '; esqueletos', ka, kb, '; propios', sum(x != y for x, y in zip(la, lb)), '; grafos de Kelvin sin cambiar', [g for g in ob if g not in IB and 'kelvin' in g][:3])
print('BIEN' if not bad else 'MAL')
