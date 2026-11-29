# Dotfiles Evangelion

Configuración de **Arch Linux y Hyprland** inspirada en *Neon Genesis Evangelion*. **Eva01** usa violeta y verde neón. **Eva02** combina rojo oscuro con ámbar. Los dos temas comparten bordes rectos, controles hexagonales y una interfaz de texto inspirada en las terminales de la serie.

[Escritorio](#escritorio) · [Menús](#menús) · [Apps](#apps) · [Inicio de sesión](#inicio-de-sesión) · [Cambio de tema](#cambio-de-tema) · [Taller EVA](#taller-eva) · [Atajos](#atajos) · [Archivos](#archivos) · [Instalación](#instalación)

## Escritorio

Las capturas estáticas de la galería se pueden abrir a 1920 × 1080. Los GIF muestran las animaciones de los menús y los logos de Fastfetch.

| Eva01 | Eva02 |
| :---: | :---: |
| [![Escritorio Eva01 con Waybar violeta y fondo de la Unidad 01](docs/media/escritorio-eva01.webp)](docs/media/escritorio-eva01.webp) | [![Escritorio Eva02 con Waybar roja y fondo de cruces iluminadas](docs/media/escritorio-eva02.webp)](docs/media/escritorio-eva02.webp) |

**Waybar** es una sola barra con divisiones internas. Muestra el reloj, cinco escritorios numerados, `TARGET //` con la app activa, el control de volumen, la batería, Bluetooth, la bandeja y el botón de notificaciones. El escritorio enfocado lleva un hexágono relleno. El brillo de los botones aparece al pasar el cursor. El botón de apagado abre Wlogout.

**Hyprland** está configurado en Lua, con reglas para tres monitores y cinco escritorios en total. El borde de las ventanas toma la paleta del tema. **Hyprpaper** cambia el fondo según la unidad seleccionada.

## Menús

| Personalización | Eva01 | Eva02 |
| --- | :---: | :---: |
| **Aplicaciones** · Rofi en cuadrícula de 4 × 3. Se ajusta a la pantalla y entra desde abajo mientras el fondo se desenfoca en su sitio. | ![Apertura y cierre del lanzador de aplicaciones en Eva01](docs/media/aplicaciones-eva01.gif)<br>[Captura en 1920 × 1080](docs/media/aplicaciones-eva01.webp) | ![Apertura y cierre del lanzador de aplicaciones en Eva02](docs/media/aplicaciones-eva02.gif)<br>[Captura en 1920 × 1080](docs/media/aplicaciones-eva02.webp) |
| **Portapapeles** · Historial de Cliphist con búsqueda en Rofi. Las capturas usan entradas de ejemplo. | ![Historial del portapapeles de Eva01 abriéndose y cerrándose](docs/media/portapapeles-eva01.gif)<br>[Captura en 1920 × 1080](docs/media/portapapeles-eva01.webp) | ![Historial del portapapeles de Eva02 abriéndose y cerrándose](docs/media/portapapeles-eva02.gif)<br>[Captura en 1920 × 1080](docs/media/portapapeles-eva02.webp) |
| **Apagado** · Panal de Wlogout con botones para bloquear, cerrar sesión, apagar, suspender y reiniciar. Conserva el acomodo al escalar en pantallas más pequeñas. | ![Apertura y cierre del menú de apagado en Eva01](docs/media/apagado-eva01.gif)<br>[Captura en 1920 × 1080](docs/media/apagado-eva01.webp) | ![Apertura y cierre del menú de apagado en Eva02](docs/media/apagado-eva02.gif)<br>[Captura en 1920 × 1080](docs/media/apagado-eva02.webp) |
| **Notificaciones** · SwayNC se desliza por la derecha y reúne los avisos, No molestar y accesos hexagonales. El sonido respeta No molestar. | ![Centro de notificaciones de Eva01 abriéndose y cerrándose](docs/media/notificaciones-eva01.gif)<br>[Captura en 1920 × 1080](docs/media/notificaciones-eva01.webp) | ![Centro de notificaciones de Eva02 abriéndose y cerrándose](docs/media/notificaciones-eva02.gif)<br>[Captura en 1920 × 1080](docs/media/notificaciones-eva02.webp) |

## Apps

| Personalización | Eva01 | Eva02 |
| --- | :---: | :---: |
| **Kitty y Fastfetch** · JetBrains Mono Nerd Font, transparencia, cursor y colores propios de cada unidad. Fastfetch muestra un logo animado de Evangelion y una fila de muestras hexagonales. | ![Kitty violeta con Fastfetch animado de Eva01](docs/media/kitty-eva01.gif)<br>[Captura en 1920 × 1080](docs/media/kitty-eva01.webp) | ![Kitty rojo con Fastfetch animado de Eva02](docs/media/kitty-eva02.gif)<br>[Captura en 1920 × 1080](docs/media/kitty-eva02.webp) |
| **btop** · Monitor del sistema con una paleta que se actualiza al cambiar de tema. | [![btop con la paleta de Eva01](docs/media/btop-eva01.webp)](docs/media/btop-eva01.webp) | [![btop con la paleta de Eva02](docs/media/btop-eva02.webp)](docs/media/btop-eva02.webp) |
| **Nautilus** · Ventana flotante y centrada, dimensionada según el monitor. Usa el tema GTK y los iconos del escritorio. | [![Nautilus con la carpeta Nuevo vacía en Eva01](docs/media/archivos-eva01.webp)](docs/media/archivos-eva01.webp) | [![Nautilus con la carpeta Nuevo vacía en Eva02](docs/media/archivos-eva02.webp)](docs/media/archivos-eva02.webp) |
| **Qt** · Paletas personalizadas para Qt 5 y Qt 6 con el estilo Fusion. | [![Qt 6 Settings con la paleta Eva01](docs/media/qt-eva01.webp)](docs/media/qt-eva01.webp) | [![Qt 6 Settings con la paleta Eva02](docs/media/qt-eva02.webp)](docs/media/qt-eva02.webp) |

Los temas **GTK 3 y GTK 4**, las paletas **Qt 5 y Qt 6** con Fusion, las variantes de carpetas **Papirus** y los cursores **Catppuccin** llevan la paleta a las aplicaciones del sistema. LibreWolf puede tomar los colores de GTK cuando usa el tema del sistema.

## Inicio de sesión

El tema `eva` de **SDDM** usa una ilustración y una paleta derivada del fondo. El selector rápido actualiza la ilustración al cambiar de unidad. En [Taller EVA](#taller-eva) puedes elegir también la foto de perfil que aparece en el formulario de contraseña.

| SDDM · Eva01 | SDDM · Eva02 |
| :---: | :---: |
| [![Pantalla de inicio de sesión de Eva01](docs/media/sddm-eva01.webp)](docs/media/sddm-eva01.webp) | [![Pantalla de inicio de sesión de Eva02](docs/media/sddm-eva02.webp)](docs/media/sddm-eva02.webp) |

## Cambio de tema

Pulsa **`Super + Shift + T`** para abrir el selector. Las tarjetas muestran los fondos de Eva01 y Eva02. La etiqueta **ACTIVO** marca el tema en uso. Elige con las flechas y **Enter** o con un clic. Pulsa **Esc** para cerrar el menú.

| Selector desde Eva01 | Selector desde Eva02 |
| :---: | :---: |
| [![Selector de temas con Eva01 activo](docs/media/selector-eva01.webp)](docs/media/selector-eva01.webp) | [![Selector de temas con Eva02 activo](docs/media/selector-eva02.webp)](docs/media/selector-eva02.webp) |

El cambio revela el escritorio nuevo con un panal que nace en el centro del borde inferior. El filo es verde al entrar a Eva01 y rojo al entrar a Eva02. La animación espera a que el fondo y Waybar estén listos.

![Demostración de la transición hexagonal al cambiar entre Eva01 y Eva02](docs/media/transicion-panal.webp)

La demostración usa las capturas de ambos escritorios y el mismo efecto que usa el selector.

También puedes cambiar de tema desde una terminal dentro de Hyprland.

```bash
~/dotfiles/cambiar_tema.sh Eva01
~/dotfiles/cambiar_tema.sh Eva02
```

## Taller EVA

**Taller EVA** es la app de escritorio para configurar los temas de Hyprland. La galería muestra los fondos de los temas instalados y señala cuál está en uso. Abre **Eva01** o **Eva02** para editarlos directamente, o pulsa **Nuevo tema** para empezar desde una base neutra o copiar uno de los dos.

- **Escritorio** permite elegir el fondo de Hyprpaper y ajustar la paleta.
- **Ajustes por aplicación** incluye Waybar, Kitty, Qt 5, Qt 6, GTK, Rofi, SwayNC, Wlogout, btop y Fastfetch. Puedes recorrerlos con **Guardar y continuar** o abrir el archivo de configuración de una sección para ajustes más detallados.
- **Inicio de sesión** permite seleccionar por separado el fondo de SDDM y la foto de perfil del formulario de contraseña. La miniatura muestra la foto guardada para el tema. **Usar original** recupera la imagen de EVA al aplicar.
- **Aplicar tema** guarda los cambios pendientes de la sección y ejecuta el cambio en segundo plano. Usa este botón para aplicar también la foto de perfil personalizada de SDDM.

La interfaz usa GTK4 y libadwaita. El instalador crea la entrada **Taller de temas EVA** en el menú de aplicaciones.

### Instalar Taller EVA

Después de desplegar los dotfiles, instala las dependencias y ejecuta el instalador de la app:

```bash
sudo pacman -S --needed gcc pkgconf gtk4 libadwaita python-pillow
cd ~/dotfiles/taller-temas
./install.sh
```

También puedes instalarla como paquete de Arch con `makepkg -si` desde esa misma carpeta. Consulta la [guía de Taller EVA](taller-temas/README.md) para más detalles.

## Atajos

| Atajo | Acción |
| --- | --- |
| `Super + Shift + T` | Abrir el selector de temas |
| `Super + R` | Buscar y abrir aplicaciones |
| `Super + Q` | Abrir Kitty |
| `Super + B` | Abrir btop en Kitty |
| `Super + E` | Abrir Nautilus |
| `Super + W` | Abrir LibreWolf |
| `Super + S` | Abrir el editor |
| `Super + N` | Abrir o cerrar el panel de notificaciones |
| `Super + Shift + V` | Abrir el historial del portapapeles |
| `Super + 1–5` | Ir a un escritorio |
| `Super + Shift + 1–5` | Mover la ventana a un escritorio |
| `Super + flechas` | Cambiar el foco entre ventanas |
| `Super + Shift + flechas` | Mover una ventana |
| `Super + Alt + flechas` | Cambiar el tamaño de una ventana |
| `Super + C` · `Super + V` · `Super + F` | Cerrar la ventana, alternar flotante o pantalla completa |
| `Super + P` · `Super + J` | Alternar el modo pseudotile o la orientación de la división |
| `Super + arrastrar con botón izquierdo o derecho` | Mover o redimensionar una ventana |
| `Super + M` | Salir de Hyprland |
| `Impr Pant` · `Super + Impr Pant` · `Super + Shift + S` | Capturar pantalla, ventana o región |

En Waybar, un clic en la campana abre SwayNC y el clic derecho alterna **No molestar**. Las teclas multimedia controlan el volumen, el silencio y el brillo.

## Archivos

| Ruta | Contenido |
| --- | --- |
| [`hypr/`](hypr/) | Monitores, escritorios, arranque de sesión, atajos, animaciones y reglas de Hyprland |
| [`themes/Eva01/`](themes/Eva01/) · [`themes/Eva02/`](themes/Eva02/) | Fondos, bordes, Waybar, Rofi, Wlogout, SwayNC, Kitty, Fastfetch, btop y Qt |
| [`gtk-theme/`](gtk-theme/) | Temas GTK 3 y GTK 4 con recursos por paleta |
| [`sddm-theme/eva/`](sddm-theme/eva/) | Pantalla de inicio de sesión de SDDM |
| [`taller-temas/`](taller-temas/) | Código, instalador y paquete de Arch para Taller EVA |
| [`cambiar_tema.sh`](cambiar_tema.sh) · [`selector-temas.py`](selector-temas.py) · [`transicion-tema.py`](transicion-tema.py) | Aplicación de paleta, selector gráfico y transición |
| [`iconos-tema.py`](iconos-tema.py) | Variantes violetas y rojas de las carpetas Papirus |
| [`themes/rofi-launcher.py`](themes/rofi-launcher.py) · [`themes/wlogout-responsivo.py`](themes/wlogout-responsivo.py) | Tamaño del lanzador y del panal de apagado según el monitor |
| [`themes/swaync-sonido.sh`](themes/swaync-sonido.sh) · [`themes/btop-tema.sh`](themes/btop-tema.sh) | Sonido de avisos y sincronización de la paleta de btop |

## Instalación

Parte de una instalación actualizada de **Arch Linux**. Clona el repo en `~/dotfiles`, la ruta que usa el atajo del selector.

```bash
git clone https://github.com/Jaime2140/Dotfiles-Evangelion.git ~/dotfiles
cd ~/dotfiles
```

Ejecuta [`deploy.sh`](deploy.sh) con tu usuario normal. El script usa `sudo` para instalar los paquetes oficiales y configurar SDDM. Instala Wlogout y los cursores Catppuccin desde el AUR, prepara las configuraciones de ambos temas y guarda los archivos que reemplaza en `~/.local/state/eva-deploy/`.

```bash
bash deploy.sh
```

Puedes instalar el editor de temas por separado en [Instalar Taller EVA](#instalar-taller-eva).

Antes de iniciar Hyprland en otro equipo, revisa las salidas y los ajustes de GPU en `~/.config/hypr/hyprland.lua`. La configuración incluye los tres monitores y las rutas DRM del equipo original. Ajusta también las salidas de `hyprpaper.conf` y de `waybar/config.jsonc` en los temas instalados.

El instalador vincula las paletas de Qt al usuario local. Si ya tienes un `~/.zshrc`, lo conserva. Puedes añadir `fastfetch` ahí si quieres que se ejecute al abrir Kitty.

Si usas SDDM, el instalador selecciona `eva` mediante `/etc/sddm.conf.d/90-eva.conf`. Si `/etc/sddm.conf` ya define un tema, ese valor tiene prioridad. La activación de `sddm.service` se hace por separado si SDDM será tu gestor de inicio de sesión.

El clic en el volumen de Waybar usa **PipeWire Volume Control** (`com.saivert.pwvucontrol`) mediante Flatpak.
