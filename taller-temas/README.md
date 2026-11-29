# Taller EVA

Panel nativo de configuración para los dotfiles EVA en Arch Linux y Hyprland. La interfaz usa C, GTK4 y libadwaita. El proceso auxiliar que modifica los archivos mantiene Python y Pillow.

## Instalar

Ejecuta `./install.sh` desde esta carpeta para instalar o actualizar tu copia local. Abre **Taller de temas EVA** desde el menú. También puedes usar `makepkg -si` para instalar el paquete de Arch.

## Personalizar un tema

1. En **Temas**, revisa la galería y el tema en uso. Pulsa **Nuevo tema**. La opción predeterminada **Base neutra** genera configuraciones y dos fondos iniciales propios. También puedes copiar Eva01 o Eva02.
2. Recorre el asistente con **Guardar y continuar**. Puedes saltar a un componente desde la barra lateral. Los cambios del formulario se guardan al cambiar de sección.
3. Elige las imágenes por separado en **Escritorio** e **Inicio de sesión**. Las miniaturas muestran tus imágenes guardadas. Las capturas de la plantilla se pueden desplegar debajo de los ajustes.
4. Guarda y pulsa **Aplicar tema** dentro de Hyprland. El escritorio se aplica en segundo plano. Si cambiaste la configuración de SDDM, el sistema puede pedir autorización.

En **Inicio de sesión → Foto de perfil** puedes elegir la imagen del formulario de contraseña. Se guarda por tema, con un recorte cuadrado centrado. **Usar original** recupera la foto de EVA al aplicar el tema desde Taller.

Eva01 y Eva02 se pueden editar directamente. El cambiador de estos dotfiles usa Kitty y Fastfetch desde el repositorio en esos dos temas. Taller EVA guarda sus ajustes en esas mismas rutas. Las secciones ofrecen controles para los ajustes comunes y un editor de texto para los archivos más detallados, como el CSS de GTK y los esquemas de Qt. El repositorio predeterminado es `~/dotfiles`. Puedes cambiarlo desde el panel lateral.
