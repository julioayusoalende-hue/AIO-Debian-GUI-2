"""Actualización de AyusOS: gestión de canales, versiones y migración."""

import hashlib
import json
import re
import subprocess
from pathlib import Path

AYUSOS_RELEASE_PATH = Path("/etc/ayusos-release")
AYUSOS_REPO_SOURCES = Path("/etc/apt/sources.list.d/ayusos.sources")
AYUSOS_KEYRING = Path("/usr/share/keyrings/ayusos-archive.gpg")

# Entorno mínimo para APT, como en el helper principal (LC_ALL=C para que
# la salida de apt-get sea estable y se pueda analizar).
_APT_ENV = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C"}
_APT_ENV_INSTALL = {**_APT_ENV, "DEBIAN_FRONTEND": "noninteractive"}


def _huella_plan(salida: str) -> str:
    """Huella SHA-256 del plan APT (líneas Inst/Remv/Purg), igual que
    huella_plan_apt() del helper principal."""
    lineas = [line for line in salida.splitlines()
              if re.match(r"^(Inst|Remv|Purg) ", line)]
    return hashlib.sha256("".join(line + "\n" for line in lineas).encode("utf-8")).hexdigest()


def _version_objetivo(salida: str) -> str | None:
    """Versión destino de ayusos-release según la simulación."""
    match = re.search(r"^Inst ayusos-release \[[^\]]*\] \(([^ )]+)", salida, re.MULTILINE)
    return match.group(1) if match else None


def _simular_actualizacion() -> tuple[bool, str, str | None, str]:
    """Simula la actualización con la disciplina del helper principal:
    `apt-get -s --no-remove install --only-upgrade ayusos-release`.

    Returns (ok, huella_plan, version_objetivo, mensaje).
    Falla cerrado si no se puede simular o si el plan propone eliminar
    paquetes.
    """
    try:
        result = subprocess.run(
            ["apt-get", "-s", "--no-remove", "install", "--only-upgrade", "ayusos-release"],
            capture_output=True, text=True, timeout=60, env=_APT_ENV,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return False, "", None, f"No se pudo simular la actualización: {exc}"
    if result.returncode != 0:
        detalle = (result.stderr or result.stdout or "").strip()
        mensaje = "No se pudo simular la actualización."
        if detalle:
            mensaje += f" {detalle[:300]}"
        return False, "", None, mensaje
    if re.search(r"^(Remv|Purg) ", result.stdout, re.MULTILINE):
        return False, "", None, "La actualización propone eliminar paquetes y se ha bloqueado."
    return True, _huella_plan(result.stdout), _version_objetivo(result.stdout), ""


def get_current_version() -> str:
    """Versión actual de AyusOS instalada."""
    for path in [AYUSOS_RELEASE_PATH, Path("/usr/lib/ayusos/version")]:
        try:
            content = path.read_text(encoding="utf-8").strip()
        except OSError:
            continue
        match = re.search(r'^AYUSOS_VERSION=["\']?([^"\'\n]+)', content, re.MULTILINE)
        if match:
            return match.group(1).strip()
        match = re.search(r"AyusOS(?: Linux)?\s+([0-9]+(?:\.[0-9]+)*)", content, re.IGNORECASE)
        if match:
            return match.group(1)
        if re.fullmatch(r"[0-9]+(?:\.[0-9]+)*", content):
            return content
    return "0.0.0"


def get_current_channel() -> str:
    """Canal actual: stable o testing."""
    # Leer de la fuente APT si existe
    if AYUSOS_REPO_SOURCES.exists():
        content = AYUSOS_REPO_SOURCES.read_text()
        if "testing" in content:
            return "testing"
    return "stable"


def get_available_versions(channel: str) -> list[dict[str, str]]:
    """Obtiene versiones disponibles desde el repositorio AyusOS.

    Usa los índices APT locales y solo acepta versiones de orígenes
    firmados de AyusOS, como check_updates(). Si el canal pedido no es
    el configurado, no hay versiones disponibles de ese canal.
    """
    if channel != get_current_channel():
        return []
    if not AYUSOS_REPO_SOURCES.is_file():
        return []
    import apt
    import apt_pkg
    from functools import cmp_to_key

    try:
        package = apt.Cache()["ayusos-release"]
    except (KeyError, OSError, SystemError):
        return []
    trusted = []
    for version in package.versions:
        origins = [origin for origin in version.origins if origin.archive != "now"]
        if origins and all(origin.trusted and origin.origin == "AyusOS" for origin in origins):
            trusted.append(version.version)
    trusted.sort(key=cmp_to_key(apt_pkg.version_compare))
    return [{"version": version, "channel": channel} for version in trusted]


def check_updates() -> tuple[bool, str | None, str | None]:
    """Comprueba el candidato del repositorio firmado usando índices APT locales."""
    current = get_current_version()
    if not AYUSOS_REPO_SOURCES.is_file():
        raise RuntimeError("No está configurado el repositorio de AyusOS.")
    import apt
    import apt_pkg
    from functools import cmp_to_key

    try:
        package = apt.Cache()["ayusos-release"]
    except (KeyError, OSError, SystemError) as exc:
        raise RuntimeError("No se pudieron consultar los índices APT de AyusOS.") from exc
    if package.installed is not None:
        current = package.installed.version
    trusted = []
    for version in package.versions:
        origins = [origin for origin in version.origins if origin.archive != "now"]
        if origins and all(origin.trusted and origin.origin == "AyusOS" for origin in origins):
            trusted.append(version.version)
    if not trusted:
        raise RuntimeError("Los índices APT locales no contienen una versión del repositorio firmado de AyusOS.")
    latest = max(trusted, key=cmp_to_key(apt_pkg.version_compare))
    newer = apt_pkg.version_compare(latest, current) > 0
    return newer, current, latest if newer else None


def perform_update(channel: str = None, dry_run: bool = False) -> tuple[bool, str]:
    """Ejecuta actualización de AyusOS.
    Returns: (exito, mensaje)"""
    if channel is None:
        channel = get_current_channel()

    if channel not in ("stable", "testing"):
        return False, "Canal inválido: use 'stable' o 'testing'"

    # Verificar llave y repo
    if not AYUSOS_KEYRING.exists():
        return False, "Falta llave de verificación del repositorio AyusOS"
    if not AYUSOS_REPO_SOURCES.exists():
        return False, "Falta configuración del repositorio AyusOS"

    # Disciplina APT del helper principal: comprobar el estado de APT
    # antes de tocar nada; si las dependencias son inconsistentes, no
    # se inicia la actualización.
    try:
        check = subprocess.run(
            ["apt-get", "check"], capture_output=True, timeout=60, env=_APT_ENV,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return False, f"No se pudo comprobar el estado de APT: {exc}"
    if check.returncode != 0:
        return False, "APT informa de dependencias inconsistentes. No se ha iniciado la actualización."

    if dry_run:
        # Vista previa con la misma simulación que usará la instalación.
        ok, huella, objetivo, mensaje = _simular_actualizacion()
        if not ok:
            return False, mensaje
        if objetivo:
            return True, (f"Simulación: se actualizaría ayusos-release a {objetivo} "
                          f"(plan APT {huella[:12]}, sin eliminaciones)")
        return True, f"Simulación: sin cambios pendientes (plan APT {huella[:12]})"

    # Crear snapshot antes de actualizar (si Timeshift está disponible).
    # El snapshot es un seguro, no un requisito: si falla se avisa, pero
    # nunca se afirma que exista un snapshot que no se creó.
    snapshot_created = False
    snapshot_error = ""
    try:
        if Path("/usr/bin/timeshift").exists():
            snap = subprocess.run(
                ["timeshift", "--create", "--comments", "Pre-update AyusOS", "--tags", "O"],
                capture_output=True, timeout=120,
            )
            if snap.returncode == 0:
                snapshot_created = True
            else:
                err = snap.stderr or b""
                if isinstance(err, bytes):
                    err = err.decode(errors="replace")
                snapshot_error = str(err).strip()
    except (OSError, subprocess.SubprocessError) as exc:
        snapshot_error = str(exc)

    old_version = get_current_version()

    try:
        # Actualizar índices APT
        subprocess.run(
            ["apt-get", "update"],
            check=True, capture_output=True, timeout=60, env=_APT_ENV,
        )

        # Simular el plan sobre los índices recién actualizados y
        # rechazarlo si propone eliminaciones.
        ok, huella, objetivo, mensaje = _simular_actualizacion()
        if not ok:
            return False, mensaje

        # El plan no puede cambiar entre la simulación y la instalación:
        # se vuelve a simular justo antes de instalar y se exige la misma
        # huella, como hace el helper principal con el plan aprobado.
        ok, huella2, _, mensaje = _simular_actualizacion()
        if not ok:
            return False, mensaje
        if huella2 != huella:
            return False, "El plan APT ha cambiado. Repite las comprobaciones antes de actualizar."

        # Instalar/actualizar ayusos-release sin permitir eliminaciones.
        subprocess.run(
            ["apt-get", "install", "-y", "--no-remove", "--only-upgrade", "ayusos-release"],
            check=True, capture_output=True, timeout=300, env=_APT_ENV_INSTALL,
        )

        # Verificar nueva versión y migrar configuración si procede
        new_version = get_current_version()
        version_warning = ""
        if objetivo and new_version != objetivo:
            if new_version == old_version:
                return False, (f"La instalación terminó pero la versión sigue siendo "
                               f"{old_version} (se esperaba {objetivo}).")
            version_warning = f" (aviso: versión instalada {new_version}, prevista {objetivo})"
        if old_version != new_version:
            migrate_config(old_version, new_version)

        # Ejecutar aplicador de onboarding para aplicar nuevos ajustes
        try:
            subprocess.run(
                ["/usr/local/libexec/ayusos-aplicar-onboarding"],
                capture_output=True, timeout=60,
            )
        except (OSError, subprocess.SubprocessError):
            pass

        msg = f"AyusOS actualizado a {new_version} (plan APT {huella[:12]}, sin eliminaciones)"
        if version_warning:
            msg += version_warning
        if snapshot_created:
            msg += " (snapshot creado antes de actualizar)"
        elif snapshot_error:
            msg += f" (aviso: no se pudo crear el snapshot: {snapshot_error[:200]})"
        return True, msg

    except subprocess.CalledProcessError as e:
        err_msg = e.stderr.decode(errors="replace") if e.stderr else str(e)
        return False, f"Error durante la actualización: {err_msg}"
    except (OSError, subprocess.SubprocessError) as e:
        return False, f"Error de sistema: {e}"


def migrate_config(old_version: str, new_version: str) -> bool:
    """Migra configuración entre versiones.

    De momento no hay migraciones definidas entre ninguna versión: la
    configuración es compatible y no hay nada que migrar. Cuando aparezca
    una migración específica, se añadirá aquí por versión.
    """
    return True


def get_changelog(version: str) -> str:
    """Obtiene changelog de una versión desde el paquete o archivo local."""
    # Intentar leer desde el paquete instalado
    changelog_paths = [
        Path("/usr/share/doc/ayusos-release/changelog.Debian.gz"),
        Path("/usr/share/doc/ayusos-release/changelog.gz"),
        Path("/usr/share/doc/ayusos-release/NEWS.gz"),
    ]
    for path in changelog_paths:
        if path.exists():
            try:
                import gzip
                with gzip.open(path, "rt", encoding="utf-8") as f:
                    content = f.read(50000)  # límite 50KB
                return content
            except (OSError, gzip.BadGzipFile):
                continue
    return f"Changelog para {version} no disponible localmente."


# CLI para helper privilegiado
def cli_check_updates() -> str:
    """Salida JSON para el helper."""
    try:
        hay, actual, nueva = check_updates()
    except RuntimeError as exc:
        return json.dumps({"error": str(exc)})
    return json.dumps({
        "update_available": hay,
        "current_version": actual,
        "new_version": nueva,
        "channel": get_current_channel(),
    })


def cli_update(channel: str, dry_run: bool = False) -> str:
    ok, msg = perform_update(channel, dry_run)
    return json.dumps({"success": ok, "message": msg})


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Uso: ayusos_update.py check|update [channel] [--dry-run]", file=sys.stderr)
        sys.exit(1)
    cmd = sys.argv[1]
    if cmd == "check":
        print(cli_check_updates())
    elif cmd == "update":
        ch = sys.argv[2] if len(sys.argv) > 2 else "stable"
        dry = "--dry-run" in sys.argv
        print(cli_update(ch, dry))
    else:
        print(f"Comando desconocido: {cmd}", file=sys.stderr)
        sys.exit(1)
