"""Junta todo el mod en un paquete. assemble.py <F:/wr-toolchain> <carpeta citadel de Deadlock> <salida.vpk>
Agrega los archivos originales de Viscous que otro mod instalado podria estar pisando (lista en assets/trabajo/restaurar.txt), para que no se mezclen."""
import sys, os, shutil, subprocess; H = os.path.dirname(os.path.abspath(__file__)); from clone_clips import lookup
tool, cit, out = sys.argv[1:4]; import clone_clips
P = cit+'/pak01_dir.vpk'; L = [x.strip() for x in open(H+'/../assets/trabajo/restaurar.txt') if x.strip()]; O = H+'/../build/orig'; shutil.rmtree(O, ignore_errors=True)
clone_clips.pak = P; F = lookup(set(L)); assert len(F) == len(L), set(L)-set(F)
for f, (pre, ar, off, ln) in F.items():
    b = pre
    if ln: h = open(P if ar == 0x7fff else P.replace('_dir', f'_{ar:03d}'), 'rb'); h.seek(off); b += h.read(ln)
    os.makedirs(os.path.dirname(f'{O}/{f}'), exist_ok=True); open(f'{O}/{f}', 'wb').write(b)
m = 'maps/ui/hero_prefabs/viscous.vpk'; os.makedirs(os.path.dirname(f'{O}/{m}'), exist_ok=True); shutil.copy(f'{cit}/{m}', f'{O}/{m}')
AD = tool+'/game/dota_addons/bx_deadlock_build'; from names import SKEL
if os.path.exists(f'{AD}/{SKEL}_c'): os.remove(f'{AD}/{SKEL}_c')   # las animaciones se compilan contra el esqueleto original, pero el de Kelvin no se toca: el juego ya lo tiene
subprocess.run([sys.executable, H+'/pack_vpk.py', out, O, H+'/../assets/tr', H+'/../build/graphs', H+'/../build/snd', AD], check=True)
