#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
[[ $(uname -sm) == 'Linux x86_64' ]] || { echo 'Se requiere Linux x86_64'; exit 1; }
/usr/bin/python -c 'import gi; gi.require_version("Gtk","4.0"); gi.require_version("Adw","1"); from gi.repository import Gtk,Adw; assert hasattr(Adw.StyleManager,"get_accent_color"), "Se requiere libadwaita 1.6 o posterior"'
opt="$HOME/.local/opt"
data="$HOME/.local/share"
engine=xdm-app-9.0.13
file="$engine-linux-x64.tar.gz"
mkdir -p "$opt" "$data/applications" "$data/icons/hicolor/512x512/apps"
stage=$(mktemp -d "$opt/.xdm-install.XXXXXXXX")
trap 'rm -rf "$stage"' EXIT
archive="vendor/$file"
if [[ ! -f "$archive" ]]; then
  archive="$stage/$file"
  curl -fL --retry 3 -o "$archive" "https://github.com/subhra74/xdm/releases/download/9.0.13/$file"
fi
echo "8a7cc7f20d5993942f8aad1e415695e751a67516ecb0a23140d9f0b08358aa06  $archive" | sha256sum -c -
tar -xzf "$archive" -C "$stage"
test -x "$stage/$engine/bin/xdm-app"
cp -R app "$stage/xdm-adwaita"
chmod +x "$stage/xdm-adwaita/xdm-app"
desktop="$data/applications/xdm-app.desktop"
while IFS= read -r line; do
  if [[ $line == Exec=* ]]; then
    printf 'Exec="%s/.local/opt/xdm-adwaita/xdm-app" %%U\n' "$HOME"
  else
    printf '%s\n' "$line"
  fi
done < assets/xdm-app.desktop.in > "$stage/xdm-app.desktop"
backup="$opt/xdm-backup-$(date +%Y%m%d-%H%M%S)-$$"
for name in "$engine" xdm-adwaita; do
  if [[ -e "$opt/$name" ]]; then
    mkdir -p "$backup"
    mv "$opt/$name" "$backup/"
  fi
  mv "$stage/$name" "$opt/"
done
if [[ -e "$desktop" ]]; then
  mkdir -p "$backup"
  cp "$desktop" "$backup/"
fi
install -m644 "$stage/xdm-app.desktop" "$desktop"
for name in xdm-cloud-red xdm-cloud-randy xdm-app io.local.XdmAdwaita; do
  icon="$data/icons/hicolor/512x512/apps/$name.png"
  if [[ -e "$icon" ]]; then
    mkdir -p "$backup/icons"
    cp "$icon" "$backup/icons/"
  fi
  install -m644 assets/xdm-cloud-red.png "$icon"
done
if command -v gtk-update-icon-cache >/dev/null; then gtk-update-icon-cache -ft "$data/icons/hicolor" || true; fi
if command -v update-desktop-database >/dev/null; then update-desktop-database "$data/applications" || true; fi
if [[ -d "$backup" ]]; then echo "Versión anterior en $backup"; fi
echo 'Instalado. Abre XDM desde el menú de aplicaciones.'
