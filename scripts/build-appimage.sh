#!/bin/bash
# Construye el AppImage de AiO Debian GUI 2.
# Uso: bash scripts/build-appimage.sh
# La versión se lee de package/DEBIAN/control (sin la época) y el artefacto
# se llama aio-debian-gui-2_<versión>_x86_64.AppImage, el nombre que espera
# el actualizador de la app (aio_core/updates.py).
# Requiere: linuxdeploy, linuxdeploy-plugin-gtk (script .sh) y appimagetool
# (variables LINUXDEPLOY, LINUXDEPLOY_PLUGIN_GTK y APPIMAGETOOL o en el
# PATH), python3 con python3-gi, gir1.2-gtk-3.0, gir1.2-vte-2.91,
# python3-apt y zsync. Se construye sobre Ubuntu 24.04: la app exige
# Python 3.11+ (datetime.UTC) y el lint del proyecto lo impone (ruff
# UP017), así que Ubuntu 22.04 (Python 3.10) no sirve de base. El
# AppImage resultante funciona en Debian 13, Ubuntu 24.04 y posteriores
# (glibc 2.39+); en Debian 12 se usa el DEB con el repositorio APT.
set -euo pipefail
cd "$(dirname "$0")/.."
umask 022

VERSION=$(sed -n 's/^Version: //p' package/DEBIAN/control | head -1)
VERSION=${VERSION#*:}
if [[ ! "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo "Versión no válida en package/DEBIAN/control: '$VERSION'" >&2
    exit 1
fi
ARCH=x86_64
APPIMAGE_NAME="aio-debian-gui-2_${VERSION}_${ARCH}.AppImage"
ZSYNC_STABLE="aio-debian-gui-2-x86_64.AppImage.zsync"
REPO="julioayusoalende-hue/AIO-Debian-GUI-2"
UPDATE_URL="zsync|https://github.com/${REPO}/releases/latest/download/${ZSYNC_STABLE}"
APPIMAGE_URL="https://github.com/${REPO}/releases/download/v${VERSION}/${APPIMAGE_NAME}"

# Herramientas (variables de entorno o PATH).
LINUXDEPLOY="${LINUXDEPLOY:-$(command -v linuxdeploy || true)}"
LINUXDEPLOY_PLUGIN_GTK="${LINUXDEPLOY_PLUGIN_GTK:-$(command -v linuxdeploy-plugin-gtk.sh || command -v linuxdeploy-plugin-gtk || true)}"
APPIMAGETOOL="${APPIMAGETOOL:-$(command -v appimagetool || true)}"
for tool in "$LINUXDEPLOY" "$LINUXDEPLOY_PLUGIN_GTK" "$APPIMAGETOOL"; do
    if [[ -z "$tool" || ! -x "$tool" ]]; then
        echo "Falta una herramienta: LINUXDEPLOY, LINUXDEPLOY_PLUGIN_GTK o APPIMAGETOOL" >&2
        echo "Pásalas por variable de entorno o ponlas en el PATH." >&2
        exit 1
    fi
done
command -v zsyncmake >/dev/null || echo "Aviso: sin zsyncmake el AppImage no llevará actualizaciones delta."
python3 -c "import gi; gi.require_version('Gtk', '3.0'); gi.require_version('Vte', '2.91'); from gi.repository import Gtk, Vte" || {
    echo "Faltan python3-gi, gir1.2-gtk-3.0 o gir1.2-vte-2.91." >&2; exit 1; }
python3 -c "import apt_pkg" || {
    echo "Falta python3-apt (el gestor de software usa apt_pkg)." >&2; exit 1; }

PYVER=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
PYLIB="/usr/lib/python${PYVER}"
DISTPACKAGES="/usr/lib/python3/dist-packages"
LIBDIR="/usr/lib/x86_64-linux-gnu"
echo "Construyendo AppImage $APPIMAGE_NAME (Python $PYVER)..."

WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
APPDIR="$WORK/AppDir"
mkdir -p "$APPDIR/usr/bin" "$APPDIR/usr/lib" "$APPDIR/usr/share"

# 1. Archivos de la app, con la misma distribución que el paquete DEB.
install -m 755 package/usr/bin/aio-debian-gui-2 "$APPDIR/usr/bin/aio-debian-gui-2"
cp -r package/usr/lib/aio-debian-gui-2 "$APPDIR/usr/lib/aio-debian-gui-2"
mkdir -p "$APPDIR/usr/lib/aio-debian-gui-2/extensions"
mkdir -p "$APPDIR/usr/lib/systemd/system"
install -m 644 package/usr/lib/systemd/system/aio-debian-gui-2-maintenance@.service \
    "$APPDIR/usr/lib/systemd/system/aio-debian-gui-2-maintenance@.service"
cp -r package/usr/share/applications "$APPDIR/usr/share/applications"
cp -r package/usr/share/metainfo "$APPDIR/usr/share/metainfo"
cp -r package/usr/share/icons "$APPDIR/usr/share/icons"
cp -r package/usr/share/keyrings "$APPDIR/usr/share/keyrings"
cp -r package/usr/share/polkit-1 "$APPDIR/usr/share/polkit-1"
cp -r package/usr/share/aio-debian-gui-2 "$APPDIR/usr/share/aio-debian-gui-2"
cp -r package/usr/share/doc "$APPDIR/usr/share/doc"

# 2. Biblioteca estándar de Python y módulos del sistema que usa la app.
cp -r "$PYLIB" "$APPDIR/usr/lib/python${PYVER}"
rm -rf "$APPDIR/usr/lib/python${PYVER}/__pycache__" \
       "$APPDIR/usr/lib/python${PYVER}/test" \
       "$APPDIR/usr/lib/python${PYVER}/idlelib" \
       "$APPDIR/usr/lib/python${PYVER}/turtledemo"
mkdir -p "$APPDIR/usr/lib/python3/dist-packages"
for module in gi cairo apt; do
    if [[ -d "$DISTPACKAGES/$module" ]]; then
        cp -r "$DISTPACKAGES/$module" "$APPDIR/usr/lib/python3/dist-packages/$module"
    fi
done
for so in "$DISTPACKAGES"/apt_pkg*.so "$DISTPACKAGES"/apt_inst*.so; do
    [[ -e "$so" ]] && cp "$so" "$APPDIR/usr/lib/python3/dist-packages/"
done

# 3. Lanzador: prepara el entorno del Python empaquetado y ejecuta la interfaz.
# linuxdeploy lo instala como AppRun.wrapped y genera un AppRun que antes
# carga los hooks de los plugins (GTK).
cat > "$WORK/AppRun" <<'EOF'
#!/bin/bash
# AppRun de AiO Debian GUI 2: entorno del Python empaquetado + interfaz.
set -e
APPDIR="$(cd "$(dirname "$0")" && pwd)"
export LD_LIBRARY_PATH="$APPDIR/usr/lib:$APPDIR/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export PYTHONPATH="$APPDIR/usr/lib/python3/dist-packages${PYTHONPATH:+:$PYTHONPATH}"
export GI_TYPELIB_PATH="$APPDIR/usr/lib/x86_64-linux-gnu/girepository-1.0${GI_TYPELIB_PATH:+:$GI_TYPELIB_PATH}"
export PYTHONNOUSERSITE=1
exec "$APPDIR/usr/bin/python3" -s "$APPDIR/usr/bin/aio-debian-gui-2" "$@"
EOF
chmod +x "$WORK/AppRun"

# Los archivos del repo pueden venir con modo 0640 (umask del entorno);
# appimagetool exige que todo sea legible.
chmod -R a+rX "$APPDIR"

# 4. linuxdeploy: empaqueta el intérprete y sus librerías, el plugin GTK
# (temas, esquemas GSettings, typelibs) y las extensiones nativas.
export DEPLOY_GTK_VERSION=3
export LINUXDEPLOY_OUTPUT_VERSION="$VERSION"
# linuxdeploy busca los plugins por nombre en el PATH; si el directorio del
# plugin contiene otros plugins (por ejemplo el de Qt como AppImage, que no
# se puede ejecutar sin FUSE) intenta consultarlos y aborta. Por eso se
# enlaza solo el plugin GTK en un directorio propio y limpio.
PLUGIN_DIR="$WORK/plugins"
mkdir -p "$PLUGIN_DIR"
ln -sf "$LINUXDEPLOY_PLUGIN_GTK" "$PLUGIN_DIR/linuxdeploy-plugin-gtk"
export PATH="$PLUGIN_DIR:$PATH"
LIBRARIES=()
for so in "$DISTPACKAGES"/apt_pkg*.so "$DISTPACKAGES"/apt_inst*.so \
          "$DISTPACKAGES"/gi/_gi*.so "$DISTPACKAGES"/cairo/_cairo*.so \
          "$LIBDIR"/libvte-2.91.so.0; do
    if [[ -e "$so" ]]; then
        LIBRARIES+=(--library "$so")
    fi
done
"$LINUXDEPLOY" --appdir "$APPDIR" \
    --executable "$(command -v python3)" \
    "${LIBRARIES[@]}" \
    --desktop-file "$APPDIR/usr/share/applications/aio-debian-gui-2.desktop" \
    --icon-file "$APPDIR/usr/share/icons/hicolor/256x256/apps/aio-debian-gui-2.png" \
    --plugin gtk \
    --custom-apprun "$WORK/AppRun"

# linuxdeploy instala el intérprete como python3.X; deja python3 apuntando a él.
if [[ ! -x "$APPDIR/usr/bin/python3" ]]; then
    ln -sf "python${PYVER}" "$APPDIR/usr/bin/python3"
fi

# VTE no forma parte de GTK: su typelib no la trae el plugin.
if [[ -f "$LIBDIR/girepository-1.0/Vte-2.91.typelib" ]]; then
    mkdir -p "$APPDIR/usr/lib/x86_64-linux-gnu/girepository-1.0"
    cp "$LIBDIR/girepository-1.0/Vte-2.91.typelib" \
        "$APPDIR/usr/lib/x86_64-linux-gnu/girepository-1.0/Vte-2.91.typelib"
fi
chmod -R a+rX "$APPDIR"

# 5. appimagetool empaqueta el AppDir; el .zsync se regenera con la URL
# versionada (el que genera appimagetool solo lleva el nombre del archivo).
mkdir -p dist
# appimagetool busca mksquashfs y zsyncmake en el PATH; viajan junto a él.
export PATH="$(dirname "$APPIMAGETOOL"):$PATH"
APPIMAGETOOL_ARGS=()
if command -v zsyncmake >/dev/null; then
    APPIMAGETOOL_ARGS=(-u "$UPDATE_URL")
fi
(cd "$WORK" && "$APPIMAGETOOL" "${APPIMAGETOOL_ARGS[@]}" "$APPDIR")
BUILT=$(ls "$WORK"/*.AppImage)
install -m 755 "$BUILT" "dist/$APPIMAGE_NAME"
if command -v zsyncmake >/dev/null; then
    # zsyncmake escribe el .zsync en el directorio actual, no junto al archivo.
    (cd dist && zsyncmake -u "$APPIMAGE_URL" "$APPIMAGE_NAME" && mv "${APPIMAGE_NAME}.zsync" "$ZSYNC_STABLE")
fi

echo "AppImage: dist/$APPIMAGE_NAME ($(stat -c%s "dist/$APPIMAGE_NAME") bytes)"
[[ -f "dist/$ZSYNC_STABLE" ]] && echo "Delta: dist/$ZSYNC_STABLE"
