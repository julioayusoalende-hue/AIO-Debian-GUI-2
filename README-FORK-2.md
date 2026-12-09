# AiO Debian GUI 2 — fork de pruebas

Fork separado de **AiO Debian GUI 1.6.19**, creado el 2026-12-09 por Julio
para probar mejoras sin comprometer la app original que ya funciona.

**La app original no se toca.** Este fork vive en
`~/workspace/aio-debian-gui-2` y en el repo
`julioayusoalende-hue/AIO-Debian-GUI-2`, publicado en GitHub el
2026-12-09: https://github.com/julioayusoalende-hue/AIO-Debian-GUI-2

## Qué cambia respecto a la original

| | Original 1.6.19 | Fork 2.0.0 |
|---|---|---|
| Paquete | `aio-debian-gui` | `aio-debian-gui-2` |
| Binario | `aio-debian-gui` | `aio-debian-gui-2` |
| Configuración | `~/.config/aio-debian-gui` | `~/.config/aio-debian-gui-2` |
| Librería | `/usr/lib/aio-debian-gui` | `/usr/lib/aio-debian-gui-2` |
| Recursos | `/usr/share/aio-debian-gui` | `/usr/share/aio-debian-gui-2` |
| Polkit | `es.aiodebian.gui.*` | `es.aiodebian.gui2.*` |
| Servicio systemd | `aio-debian-gui-maintenance@.service` | `aio-debian-gui-2-maintenance@.service` |
| Llavero GPG | `/usr/share/keyrings/aio-debian-gui.gpg` | `/usr/share/keyrings/aio-debian-gui-2.gpg` |
| Repo APT / releases | `AIO-Debian-GUI` | `AIO-Debian-GUI-2` (publicado el 2026-12-09) |

Co-instalable con la original: no entra en conflicto con
`aio-debian-gui` ni rompe `ayusos-control-center`. Los 4 archivos
que compartían nombre con la original (hooks de GRUB/APT) se
renombraron a versión `-2` (`99aio-grub-names-2`,
`31_aio_ayusos_2`, `zzzz-aio-grub-names-2`), y el script de AyusOS
no duplica la entrada de GRUB si la original ya está instalada.

## Mejoras aplicadas en este fork

1. **GPG para SHA256SUMS (prioridad 1 de la auditoría)**
   - `aio_core/updates.py`: la actualización por AppImage exige
     `SHA256SUMS` **y** `SHA256SUMS.sig`, y verifica la firma con
     `gpgv` contra el llavero del proyecto antes de confiar en el hash.
     Sin firma válida, aborta. No vuelve a la original.
   - `.github/workflows/release-checksums.yml`: genera `SHA256SUMS`
     con los `.deb` **y** las AppImage (antes solo `.deb`, por eso la
     AppImage no aparecía), y lo firma. Necesita los secretos
     `GPG_PRIVATE_KEY` y `GPG_KEY_ID` en el repo del fork.
   - La huella de la clave de firma aún no está fijada en el código:
     `docs/gpg.md` la deja como `<FINGERPRINT_DE_LA_CLAVE>`. Cuando
     Julio tenga la clave, se añade la comprobación exacta de huella.
2. **Polkit del reloj**: `es.aiodebian.gui2.reloj` pasa de
   `allow_active=yes` a `auth_admin`.
3. **Ghostty**: ya no se abre la descarga directa como si estuviera
   verificada. Se abre la página de releases y se avisa de comprobar
   el `.sha256` publicado antes de ejecutarla.

## Lo que NO se ha tocado en este fork

- `ayusos-control-center/` y `host-package/`: se dejan como en la
  original. La mejora de `ayusos_update.py` (disciplina APT con
  `--no-remove` y simulación previa, comprobar el retorno de Timeshift
  y quitar el gancho de test `AIO_TEST_AYUSOS_UPDATE`) queda pendiente
  en la extensión AyusOS, no en este fork.
- La sesión Secret Service en texto plano (`browser_secrets.py`,
  `OpenSession("plain", …)`): cambiarla a una sesión cifrada DH
  exige rehacer cómo se descifran los secretos; se deja pendiente
  para no romper la copia de contraseñas del navegador sin probarlo.

## Cómo probarlo sin tocar la original

No instalarlo todavía a ciegas. Pasos recomendados, en una máquina
de pruebas o una VM antes que en el sistema principal:

```bash
cd ~/workspace/aio-debian-gui-2
./scripts/build-deb.sh
# Revisar dist/aio-debian-gui-2_2.0.0_all.deb
# Instalar solo en pruebas:
sudo dpkg -i dist/aio-debian-gui-2_2.0.0_all.deb
aio-debian-gui-2
```

- La original sigue siendo `aio-debian-gui` y se puede seguir usando.
- La fuente APT del fork apunta a `AIO-Debian-GUI-2`, que ya está
  publicado en GitHub pero aún no sirve un repo APT: hasta que se
  publique ese repo APT, `apt update` dará error
  solo para esa fuente. Si molesta durante las pruebas, desactiva
  temporalmente `/etc/apt/sources.list.d/aio-debian-gui-2.sources`.
- Para desinstalar el fork sin tocar la original:
  `sudo apt remove aio-debian-gui-2`

## Publicación en GitHub (repo publicado el 2026-12-09)

1. ~~Crear en GitHub el repo `AIO-Debian-GUI-2` (vacío)~~ — hecho,
   y el fork está subido en `main` con los workflows incluidos.
2. Crear la release v2.0.0 (pendiente: necesita la clave GPG de firma).
3. Configurar en ese repo los secretos `GPG_PRIVATE_KEY` y
   `GPG_KEY_ID` para firmar `SHA256SUMS`.
4. Publicar el repo APT del fork cuando esté listo.

## Estado de verificación

- No se ha ejecutado, compilado, instalado ni probado el código en
  este entorno. Solo se ha editado por texto y revisado por lectura.
- El test `scripts/test-updater.py` se actualizó para el nuevo flujo
  GPG, con la verificación simulada; no se ejecutó aquí.
