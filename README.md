# Bex & Bogg sobre Viscous (Deadlock)

Herramientas para armar, a partir de **tus propias copias instaladas** de Dota 2 y Deadlock, un mod que reemplaza a Viscous por Bex & Bogg. Acá solo va el código: modelos, texturas, sonidos y paquetes son de Valve y no se publican (ver `.gitignore`).

## Qué hace
- Bex con Bogg en su caldero en el lugar del arma; pelo, falda, mangas y tentáculos con física.
- Disparo principal y secundario: los originales de Viscous, efectos y sonidos.
- Primera habilidad: vuela el bicho de Cosmic Horrors y al reventar asoman tentáculos; el estallido y el charco son los de Viscous con los colores de Bogg.
- Golpe: el tentáculo del Aghanim's Scepter en vez del puño: uno solo, sale de la tierra hacia arriba y cae de un latigazo.
- Cubo: de carne.
- Definitiva: la Masa Aullante de Dota, con las bocas abiertas, y tentáculos finos que salen disparados hacia donde dobla, se clavan en el piso, tiran mientras la bola llega y se sueltan. Los cuatro tentáculos fijos que trae el modelo de Dota se cortan en `ball.py`, y la bola va con un solo hueso y sin física: el juego la mueve sin animaciones y un hueso suelto queda clavado en el mundo, estirando la malla.
- Correr, deslizarse, saltar e impulsarse usan el movimiento original de Viscous.
- Sonidos, voces, iconos, retratos y nombre.

## Orden de armado
1. `clone_graphs.py`, `build_clips.py`, `clone_clips.py`
2. `build_textures.py`, `build_materials.py`
3. `refit_mesh.py`, `refit_props.py`, `build_model.py`, `build_props.py`
4. `cable_tex.py` (en Blender), `build_cable.py`, `build_effects.py`
5. `build_sounds.py`, `render_icons.py`, `build_ui.py`
6. `assemble.py`, `verify_pack.py`

## En línea
El servidor no manda nombres de animaciones: manda el grafo original de Viscous y un número de una tabla que cada máquina arma recorriendo los grafos. Por eso los grafos principales y el esqueleto conservan su nombre, y `names.py` elige nombres nuevos (solo para lo que Viscous comparte con Kelvin) que caen en el mismo lugar de la tabla. `check_order.py` lo comprueba; si no coincide, el personaje queda en T en las partidas en línea aunque en el refugio se vea bien.

## Color
`build_textures.py` oscurece y satura los colores de Dota, y la textura de sombra es el mismo color más oscuro, casi sin tinte: si se la tiñe, todo el personaje cambia de gama en el juego.

## Archivos del juego
`assets/trabajo/dl.txt` y `core.txt` son las listas de lo que ya traen los paquetes `citadel` y `core`. Hay que mirar las dos antes de sumar una textura de Dota: si el nombre ya existe, el mod la cambia en todo el juego. `assets/trabajo/restaurar.txt` lista los originales que otro mod instalado podría estar pisando.

`overlaps.py` busca esos casos: sigue todas las referencias del paquete y avisa qué recursos del juego está cambiando otro mod. Así apareció por qué la bola del disparo secundario se veía transparente: un paquete de mejoras de rendimiento había rehecho su material con una textura de opacidad cero. Sirve para cualquier mod, no solo este.

## Pruebas
`sim_tendrils.py` ensaya los tentáculos de la bola a distintos cuadros por segundo.

Para mirar sin abrir el juego: `view_mod.py`, `view_props.py`. `coverage.py` mide cuánto tapa el personaje desde atrás.

## Instalar
Con Deadlock cerrado, copiar el paquete a `game/citadel/addons/` con un número menor que el de cualquier otro mod de Viscous.
