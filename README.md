# XDM Adwaita

Versión personal para Linux x86_64. La interfaz en Python, GTK 4 y libadwaita se comunica mediante un puente Java con el motor de [Xtreme Download Manager 9.0.13](https://github.com/subhra74/xdm/releases/tag/9.0.13). Conserva los iconos personalizados del lanzador y la bandeja. Es un proyecto independiente del repositorio oficial.

![Ventana principal de XDM Adwaita con filtros por estado y tipo de archivo](capturas/descargas.png)

## Restaurar en Arch Linux

Cierra XDM desde el menú de la bandeja si está abierto. Instala las dependencias del sistema una vez.

```bash
sudo pacman -S --needed python python-gobject gtk4 libadwaita curl tar gzip yt-dlp deno ffmpeg
```

Si tienes el respaldo local, extráelo y abre una terminal en la carpeta xdm-adwaita. Si usas GitHub, inicia sesión con GitHub CLI y obtén el proyecto.

```bash
gh repo clone Maxdesigna7x/xdm-adwaita
cd xdm-adwaita
```

En ambos casos, ejecuta como usuario normal

```bash
bash install.sh
```

Abre **XDM** desde el menú o ejecuta `~/.local/opt/xdm-adwaita/xdm-app`. Revisa las preferencias de inicio automático y la integración del navegador en el equipo nuevo.

El instalador requiere libadwaita 1.6 o posterior y /usr/bin/python con PyGObject. Busca el paquete original en `vendor/xdm-app-9.0.13-linux-x64.tar.gz` y lo descarga del proyecto oficial si falta. Verifica SHA-256 antes de extraerlo. El respaldo local incluye el paquete. GitHub solo conserva la personalización y el instalador. Las herramientas de video pueden necesitar actualizaciones o acceso a internet.

## Ubicaciones

- `~/.local/opt/xdm-adwaita/` contiene la interfaz, el lanzador y el puente.
- `~/.local/opt/xdm-app-9.0.13/` contiene el motor y su Java integrado. El puente depende de esta versión.
- `~/.local/share/applications/xdm-app.desktop` registra el acceso del menú.
- `~/.local/share/xdm-app/` contiene los datos personales, tareas y preferencias. Se excluye del respaldo, al igual que los archivos descargados y la configuración del navegador.

Al reinstalar se conserva la instalación anterior en `~/.local/opt/xdm-backup-*`. El instalador no modifica los datos personales.

## Desarrollo

Edita la interfaz en `app/xdm-adwaita.py` y el puente en `src/Bridge.java`. El puente compilado ya está incluido. Para regenerarlo tras instalar el motor, ejecuta `bash build.sh` con Java 25 disponible. El script obtiene Eclipse ECJ 3.41.0 y comprueba su hash. Puedes indicar JAVA y ECJ_JAR para usar archivos locales. Vuelve a instalar para aplicar los cambios. Guarda los cambios en Git y súbelos para mantener actualizado el respaldo remoto.

Código bajo GPLv3. Véase [LICENSE](LICENSE) y el [código del proyecto original](https://github.com/subhra74/xdm/tree/9.0.13).
