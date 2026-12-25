# Bex & Bogg sobre Viscous (Deadlock)

Herramientas para armar, a partir de **tus propias copias instaladas** de Dota 2 y Deadlock, un mod que reemplaza a Viscous por Bex & Bogg. Acá solo va el código: modelos, texturas, sonidos y paquetes son de Valve y no se publican (ver `.gitignore`).

## Qué hace
- Bex con Bogg en su caldero en el lugar del arma; pelo, falda, mangas y tentáculos con física.
- Primera habilidad: el proyectil y el impacto de Cosmic Horrors.
- Golpe: el tentáculo del Aghanim's Scepter en vez del puño, con tentáculos chicos alrededor.
- Cubo: de carne.
- Definitiva: bola carnosa con bocas y tentáculos, y brazos que se clavan en el piso y tiran hacia donde rueda.
- Sonidos, voces, iconos, retratos y nombre.

## Orden de armado
1. `clone_graphs.py`, `build_clips.py`, `clone_clips.py`
2. `build_textures.py`, `build_materials.py`
3. `refit_mesh.py`, `refit_props.py`, `build_model.py`, `build_props.py`
4. `build_effects.py`
5. `build_sounds.py`, `render_icons.py`, `build_ui.py`
6. `assemble.py`, `verify_pack.py`

Para mirar sin abrir el juego: `view_mod.py`, `view_props.py`. `coverage.py` mide cuánto tapa el personaje desde atrás.

## Instalar
Con Deadlock cerrado, copiar el paquete a `game/citadel/addons/` con un número menor que el de cualquier otro mod de Viscous.
