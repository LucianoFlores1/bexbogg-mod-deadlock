"""Mira las poses de los tentaculos. blender -b --factory-startup --python view_props.py -- salida.png modelo [cuadros,...]  (BALL=1 agrega la bola)"""
import sys, os; H_ = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H_); import numpy as np; from view import grid
a = sys.argv[sys.argv.index('--')+1:]; E = os.environ; z = np.load(H_+'/../assets/props.npz'); p = np.load(H_+'/../assets/poses.npz'); X = H_+'/../assets/tex/'; fr = [int(x) for x in a[2].split(',')] if len(a) > 2 else sorted(int(k.split('|V')[1]) for k in p.files if k.startswith(a[1]+'|V')); C = []
for f in fr:
    c = [(p[f'{a[1]}|V{f}'], p[a[1]+'|N'], p[a[1]+'|U'], p[a[1]+'|F'], X+('tend_c.png' if a[1] == 'viscous_puddle_punch_model' else 'ball_c.png'))]
    if E.get('BALL'): c += [(z['ball_P'], z['ball_N'], z['ball_U'], z['ball_F'], X+'ball_c.png'), (z['bcau_P'], z['bcau_N'], z['bcau_U'], z['bcau_F'], X+'caul_c.png')]
    C.append(c)
grid(a[0], C, E.get('CAM', 'tresd'), float(E.get('D', 8)), float(E.get('Y', 1.3)), float(E.get('HT', 3)), cols=int(E.get('COLS', 6)))
