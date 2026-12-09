"""Lógica de versiones y AppImage sin dependencias de GTK ni Polkit.

Fork AiO Debian GUI 2: la autoactualización por AppImage exige ahora
SHA256SUMS firmado (SHA256SUMS.sig) y lo verifica con gpgv contra el
llavero del proyecto. Si falta la firma o no es válida, se aborta.
"""
import hashlib
import json
import os
import platform
import re
import subprocess
import tempfile
import urllib.request

# Fork AiO Debian GUI 2: no actualizar nunca desde el repo original.
HOMEPAGE = "https://github.com/julioayusoalende-hue/AIO-Debian-GUI-2"
RELEASE_API = "https://api.github.com/repos/julioayusoalende-hue/AIO-Debian-GUI-2/releases/latest"
MAX_APPIMAGE_SIZE = 256 * 1024 * 1024
MAX_SIGNATURE_SIZE = 65536

# Llavero del proyecto. Primero el del sistema, luego el del paquete.
_KEYRING_SYSTEM = "/usr/share/keyrings/aio-debian-gui-2.gpg"
_KEYRING_PACKAGE = os.path.normpath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "..", "..", "..", "share", "keyrings",
    "aio-debian-gui-2.gpg"))

# Huella de la clave de firma de releases de AiO Debian GUI 2
# (AiO Debian GUI 2 <epdc@msn.com>, Ed25519, creada el 2026-12-09).
_SIGNING_KEY_FINGERPRINT = "512197AC8B584AABC35B9B551DA24F7883FECFB4"


def _llavero_proyecto():
    for ruta in (_KEYRING_SYSTEM, _KEYRING_PACKAGE):
        if os.path.isfile(ruta):
            return ruta
    raise RuntimeError("Falta el llavero GPG del proyecto (aio-debian-gui-2.gpg).")


def verificar_firma_sha256sums(url_firma, ruta_sums):
    """Verifica SHA256SUMS con gpgv contra el llavero del proyecto.

    Falla cerrado si falta la firma, gpgv falla, no hay VALIDSIG o la
    firma no es de la clave de releases de AiO Debian GUI 2
    (_SIGNING_KEY_FINGERPRINT).
    """
    with tempfile.TemporaryDirectory(prefix="aio-debian-gui-2-gpgv-") as temporal:
        ruta_firma = os.path.join(temporal, "SHA256SUMS.sig")
        request = urllib.request.Request(
            url_firma, headers={"User-Agent": "aio-debian-gui-2-updater"})
        with urllib.request.urlopen(request, timeout=20) as respuesta:
            datos_firma = respuesta.read(MAX_SIGNATURE_SIZE + 1)
        if not datos_firma.strip() or len(datos_firma) > MAX_SIGNATURE_SIZE:
            raise RuntimeError("La firma SHA256SUMS.sig está vacía o es demasiado grande.")
        with open(ruta_firma, "wb") as archivo:
            archivo.write(datos_firma)
        proc = subprocess.run(
            ["gpgv", "--keyring", _llavero_proyecto(), "--status-fd", "1",
             ruta_firma, ruta_sums],
            capture_output=True, text=True, timeout=30, check=False,
        )
        if proc.returncode != 0:
            raise RuntimeError("La firma GPG de SHA256SUMS no es válida.")
        huella = None
        for linea in (proc.stdout or "").splitlines():
            if linea.startswith("[GNUPG:] VALIDSIG "):
                huella = linea.split()[2]
                break
        if huella is None:
            raise RuntimeError("SHA256SUMS no tiene una firma GPG válida del proyecto.")
        if huella != _SIGNING_KEY_FINGERPRINT:
            raise RuntimeError("La firma GPG no es de la clave de releases de AiO Debian GUI 2.")

# Arquitecturas soportadas para AppImage
APOYADAS = {
    "x86_64": "x86_64",
    "amd64": "x86_64",
    "aarch64": "aarch64",
    "arm64": "aarch64",
}


def arquitectura_appimage():
    """Devuelve la arquitectura normalizada para AppImage (x86_64, aarch64) o lanza RuntimeError."""
    maquina = platform.machine().lower()
    if maquina in APOYADAS:
        return APOYADAS[maquina]
    raise RuntimeError(
        f"Arquitectura no soportada: {platform.machine()}. "
        f"Arquitecturas soportadas: x86_64, aarch64."
    )

def version_numerica(version):
    """Convierte versión a tupla comparable. Acepta formatos: 1.2.3, v1.2.3, 1.2.3~testing.4"""
    # Quitar prefijo v y sufijo ~testing.N
    version = version.lstrip("v")
    version = re.sub(r"~testing\.\d+$", "", version)
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)", version)
    return tuple(map(int, match.groups())) if match else None


def obtener_release_actualizacion():
    arch = arquitectura_appimage()
    request = urllib.request.Request(
        RELEASE_API, headers={"User-Agent": "aio-debian-gui-2-updater", "Accept": "application/vnd.github+json"}
    )
    with urllib.request.urlopen(request, timeout=15) as respuesta:
        if respuesta.status != 200:
            raise RuntimeError("No se pudo consultar GitHub Releases.")
        datos = json.load(respuesta)
    version = str(datos.get("tag_name", "")).lstrip("v")
    if not version_numerica(version):
        raise RuntimeError("La versión de GitHub no tiene un formato válido.")
    archivos = {a.get("name"): a.get("browser_download_url") for a in datos.get("assets", [])}
    nombre = f"aio-debian-gui-2_{version}_{arch}.AppImage"
    url = archivos.get(nombre)
    url_hash = archivos.get("SHA256SUMS")
    url_firma = archivos.get("SHA256SUMS.sig")
    if not (url and url_hash and url_firma
            and url.startswith(HOMEPAGE + "/releases/download/")
            and url_hash.startswith(HOMEPAGE + "/releases/download/")
            and url_firma.startswith(HOMEPAGE + "/releases/download/")):
        raise RuntimeError(
            f"La Release no contiene un AppImage válido para {arch} con "
            f"SHA256SUMS y SHA256SUMS.sig. Buscado: {nombre}"
        )
    return version, nombre, url, url_hash, url_firma


def descargar_appimage_verificado(version, nombre, url, url_hash, url_firma=None, directorio_descargas=None):
    if not url_firma:
        raise RuntimeError("Falta SHA256SUMS.sig: no se actualiza sin firma GPG.")
    # Descargar SHA256SUMS a un archivo temporal y verificar su firma
    # antes de confiar en ningún hash que contenga.
    fd_sums, ruta_sums = tempfile.mkstemp(prefix=".aio-debian-gui-2-", suffix=".sums")
    try:
        with os.fdopen(fd_sums, "wb") as archivo:
            with urllib.request.urlopen(
                urllib.request.Request(url_hash, headers={"User-Agent": "aio-debian-gui-2-updater"}), timeout=20
            ) as respuesta:
                datos = respuesta.read(65536 + 1)
                if len(datos) > 65536:
                    raise RuntimeError("SHA256SUMS es demasiado grande.")
                archivo.write(datos)
        verificar_firma_sha256sums(url_firma, ruta_sums)
        with open(ruta_sums, encoding="utf-8") as archivo:
            checksums = archivo.read()
    finally:
        if os.path.exists(ruta_sums):
            os.unlink(ruta_sums)
    esperada = None
    for linea in checksums.splitlines():
        partes = linea.split()
        if len(partes) == 2 and partes[1].lstrip("*") == nombre and re.fullmatch(r"[0-9a-fA-F]{64}", partes[0]):
            esperada = partes[0].lower()
    if not esperada:
        raise RuntimeError("No existe una suma SHA-256 verificable para el AppImage.")
    destino = os.path.join(directorio_descargas or os.path.expanduser("~/Downloads"), nombre)
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    # Descarga a archivo temporal privado y renombrado atómico; nunca reemplaza el AppImage activo.
    fd, temporal = tempfile.mkstemp(prefix=".aio-debian-gui-2-", suffix=".part", dir=os.path.dirname(destino))
    try:
        resumen = hashlib.sha256()
        acumulado = 0
        with os.fdopen(fd, "wb") as archivo:
            with urllib.request.urlopen(
                urllib.request.Request(url, headers={"User-Agent": "aio-debian-gui-2-updater"}), timeout=45
            ) as respuesta:
                while True:
                    bloque = respuesta.read(1024 * 1024)
                    if not bloque:
                        break
                    acumulado += len(bloque)
                    if acumulado > MAX_APPIMAGE_SIZE:
                        raise RuntimeError("El AppImage excede el tamaño máximo permitido.")
                    resumen.update(bloque)
                    archivo.write(bloque)
        if resumen.hexdigest() != esperada:
            raise RuntimeError("La suma SHA-256 no coincide: se ha descartado la descarga.")
        os.chmod(temporal, 0o755)
        os.replace(temporal, destino)
        return destino
    finally:
        if os.path.exists(temporal):
            os.unlink(temporal)




def estado_actualizacion_app(formato, version_instalada, app_id):
    """Consulta solo la disponibilidad; no instala ni actualiza índices.

    El formato determina la fuente efectiva. APT y Flatpak consultan sus
    repositorios configurados (posiblemente con caché antigua). AppImage
    consulta la última publicación verificada en GitHub.
    """
    import subprocess

    def resultado(estado, detalle, version=None):
        return {"status": estado, "detail": detalle, "version": version}

    if formato == "deb":
        try:
            proc = subprocess.run(
                ["apt-cache", "policy", "aio-debian-gui-2"],
                capture_output=True, text=True, timeout=12, check=False,
                env={**os.environ, "LC_ALL": "C"},
            )
            if proc.returncode:
                raise RuntimeError((proc.stderr or "No se pudo consultar APT.")[:260])
            match = re.search(r"^\s*Candidate:\s*(\S+)", proc.stdout, re.M)
            if not match or match.group(1) == "(none)":
                return resultado("unknown", "No hay versión candidata en los índices APT.")
            candidata = match.group(1)
            if not version_instalada or not re.search(r"^[0-9]", version_instalada):
                return resultado("unknown", "No se pudo identificar la versión DEB instalada.")
            compara = subprocess.run(
                ["dpkg", "--compare-versions", candidata, "gt", version_instalada],
                capture_output=True, text=True, timeout=10, check=False,
            )
            if compara.returncode not in (0, 1):
                raise RuntimeError("No se pudieron comparar las versiones de Debian.")
            if compara.returncode == 0:
                return resultado("available",
                    f"Instalada: {version_instalada}. Disponible en APT: {candidata}.", candidata)
            return resultado("current",
                f"Instalada: {version_instalada}. Al día según los índices APT locales.", candidata)
        except (OSError, subprocess.TimeoutExpired, RuntimeError) as exc:
            return resultado("unknown", f"No se pudo consultar APT: {exc}")

    if formato == "flatpak":
        try:
            proc = subprocess.run(
                ["flatpak-spawn", "--host", "flatpak", "remote-ls", "--user",
                 "--updates", "--app", "--columns=application"],
                capture_output=True, text=True, timeout=30, check=False,
            )
            if proc.returncode:
                raise RuntimeError((proc.stderr or "Consulta Flatpak fallida.")[:260])
            if app_id in proc.stdout.splitlines():
                return resultado("available",
                    f"Hay una actualización de AiO en el repositorio Flatpak configurado (instalada: {version_instalada}).")
            return resultado("current",
                f"Sin actualizaciones según los metadatos Flatpak locales (instalada: {version_instalada}).")
        except (OSError, subprocess.TimeoutExpired, RuntimeError) as exc:
            return resultado("unknown", f"No se pudo consultar el repositorio Flatpak: {exc}")

    if formato == "appimage":
        try:
            reciente, _nombre, _url, _sha, _firma = obtener_release_actualizacion()
            actual = version_numerica(version_instalada)
            if actual is None:
                return resultado("unknown", "No se pudo identificar la versión de la AppImage actual.")
            if version_numerica(reciente) > actual:
                return resultado("available",
                    f"Instalada: {version_instalada}. Última versión publicada: {reciente}.", reciente)
            return resultado("current",
                f"Instalada: {version_instalada}. Última versión publicada: {reciente}.", reciente)
        except Exception as exc:
            return resultado("unknown", f"No se pudo consultar GitHub Releases: {exc}")

    return resultado("unsupported",
        "Esta edición no dispone de actualización automática integrada.")
