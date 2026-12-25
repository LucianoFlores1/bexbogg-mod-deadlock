"""Nombres propios para lo que Viscous comparte con Kelvin (clips y grafos), elegidos para que funcionen tambien en linea.

En una partida la pose la calcula el servidor, que tiene los archivos originales: manda que grafo usar y, por cada clip, su posicion en una
tabla que cada maquina arma recorriendo los recursos del grafo y ubicandolos segun el hash del nombre. Por eso:
  - el grafo raiz y el esqueleto conservan el nombre original (con otro esqueleto el motor descarta el clip y deja la pose T);
  - cada copia lleva un nombre cuyo hash cae en el mismo casillero que el original, asi la tabla queda en el mismo orden.
Todos los nombres tienen el largo del original, para poder cambiarlos dentro de un archivo compilado."""
import os, re, json, itertools; from s2res import mm64
FILE = os.path.dirname(os.path.abspath(__file__))+'/../assets/nombres.json'; BITS = 12; M = (1 << 64)-1; AB = '0123456789abcdefghijklmnopqrstuvwxyz'
SKEL = 'models/heroes_staging/kelvin_v2/maya/kelvin.vnmskel'; REF = re.compile(r'[\w/.+]+\.vnm(?:clip|skel|graph)[\w+.]*'); SIB = '+non_additive.vnmclip'
def home(p):
    """casillero (bits bajos del hash que usa la tabla del motor)"""
    x = mm64(p.encode()); x = ((x >> 33) ^ x)*0xff51afd7ed558ccd & M; x = ((x >> 33) ^ x)*0xc4ceb9fe1a85ec53 & M; return ((x >> 33) ^ x) & 0xffffffff
_N = json.load(open(FILE)) if os.path.exists(FILE) else {}
def _find(p):
    want = home(p) & (1 << BITS)-1
    for t in itertools.product(AB, repeat=4):
        t = ''.join(t); q = p.replace('kelvin_v2/clip/', f'bexbogg/c_{t}/') if '/clip/' in p else p.replace('hero/kelvin/kelvin_', f'hero/bexbgg/bx{t}_').replace('+kelvin', '+bx'+t)
        assert q != p and len(q) == len(p), p
        if home(q) & (1 << BITS)-1 == want: return q
    raise ValueError(p)
def new(p):
    if isinstance(p, bytes): return new(p.decode()).encode()
    tail = '_c' if p.endswith('_c') else ''; p = p[:len(p)-len(tail)]
    if p.endswith(SIB) and p.count('.vnmclip') == 2: return new(p[:-len(SIB)])+SIB+tail
    if p == SKEL or 'kelvin' not in p: return p+tail   # el esqueleto y lo que es solo de Viscous se quedan con su nombre
    if p not in _N: _N[p] = _find(p)
    return _N[p]+tail
def text(s): return REF.sub(lambda m: new(m.group(0)), s)
def save(): json.dump(_N, open(FILE, 'w'), indent=0, sort_keys=True)
