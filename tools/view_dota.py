"""Hoja de poses de Dota. blender -b --factory-startup --python view_dota.py -- salida.png glb clip:t ...  (CAM, D, Y, HT, HIDE)"""
import sys, os, glob; H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_); from glbmesh import *; from view import grid
a = sys.argv[sys.argv.index('--')+1:]; w = Glb(a[1]); E = os.environ; hide = [h for h in E.get('HIDE', '').split(',') if h]; pr = [p for p in parts(w) if not any(h in p[1] or h in p[0] for h in hide)]; T = {}
AL = {'bogg_cauldron': 'cauldron', 'bex_eye_shadow': 'bex_eyeshadow'}
for p in pr: f = [x for x in glob.glob(H_+'/../assets/png/**/*.png', recursive=True) if os.path.basename(x).startswith(AL.get(p[1], p[1])+('_trans' if 'eye_sh' in p[1] else '_color'))]; T[p[1]] = f[0] if f else (.5, .5, .5)
C = []
for q in a[2:]: c, t = q.rsplit(':', 1); C.append([(skin(w, P, j, W, c, float(t)) if c != '-' else P, N, U, F, T[m]) for _, m, P, N, U, j, W, F in pr if 'eye_sh' not in m])
grid(a[0], C, E.get('CAM', 'tres'), float(E.get('D', 6.5)), float(E.get('Y', 2.2)), float(E.get('HT', 3.)), cols=int(E.get('COLS', 5)))
