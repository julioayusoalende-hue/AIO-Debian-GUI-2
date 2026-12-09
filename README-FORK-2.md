# AiO Debian GUI 2 — fork de pruebas

Fork separado de **AiO Debian GUI 1.6.19**, creado el 2026-12-09 por Julio
para probar mejoras sin comprometer la app original que ya funciona.

**La app original no se toca.** Este fork vive en
`~/workspace/aio-debian-gui-2` y en el repo
`julioayusoalende-hue/AIO-Debian-GUI-2`, publicado en GitHub el
2026-12-09: https://github.com/julioayusoalende-hue/AIO-Debian-GUI-2

## Qué cambia respecto a la original

| | Original 1.6.19 | Fork 2.0.5 |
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
   - La huella de la clave de firma está fijada en el código
     (`aio_core/updates.py`, `512197AC8B584AABC35B9B551DA24F7883FECFB4`)
     y recogida en `docs/gpg.md`; el verificador rechaza cualquier
     firma con otra huella.
2. **Polkit del reloj**: `es.aiodebian.gui2.reloj` pasa de
   `allow_active=yes` a `auth_admin`.
3. **Ghostty**: la AppImage se descarga y se verifica automáticamente
   antes de abrirla. El publicador no publica ningún `.sha256`: cada
   release trae la AppImage y su `.zsync`, cuya cabecera trae el SHA-1
   del archivo completo. AiO descarga el `.zsync`, comprueba nombre y
   longitud, descarga la AppImage calculando su SHA-1 y solo la guarda
   (ejecutable, en Descargas) y la abre si el hash coincide. Si algo
   no cuadra, se descarta la descarga y no se abre nada.

4. **Secret Service cifrado**: la clave del navegador ya no viaja en
   texto plano por el bus de sesión (`browser_secrets.py`). La sesión es
   `dh-ietf1024-sha256-aes128-cbc-pkcs7` (Diffie-Hellman RFC 2409,
   HKDF-SHA256, AES-128-CBC con PKCS#7), con la codificación mínima del
   secreto compartido (gnome-keyring/libsecret) y la de 128 bytes de la
   especificación como alternativa al descifrar. Sin soporte DH, la
   operación falla en vez de enviar la clave sin cifrar.

5. **Extensión AyusOS visible en el fork**: la extensión se instala
   ahora en `/usr/lib/aio-debian-gui-2/extensions/ayusos/` (antes en la
   ruta original), así que la GUI del fork la descubre con
   `load_extensions()` sin depender del paquete original. La detección
   de AyusOS no cambia: en un Debian normal la extensión se descubre
   pero no se activa; las pestañas AyusOS solo aparecen en AyusOS. Los
   tests cubren el descubrimiento real con `AIO_EXTENSIONS_DIR`.

6. **Control-center del fork gestiona la app del fork**: todas las
   referencias internas a la app original (helper, scheduler,
   configuración de usuario, schedules, passwordless, binario e icono)
   apuntan ahora a las rutas `-2`, así que probar el fork ya no toca
   el estado de la original. Los scripts de inicio de sesión de
   AyusOS (`ayusos-aio-inicial`, `ayusos-aio-autorizar`,
   `ayusos-aio-limpiar-usuario`) gestionan también la app `-2`.

7. **Helper de extensiones verificado**: el helper privilegiado ya no
   hace `source` de un `helper.sh` sin comprobar nada. Antes de
   cargarlo exige que el archivo y cada carpeta hasta la raíz de
   extensiones sean de root, no escribibles por grupo ni otros y no
   sean enlaces simbólicos; la extensión que no cumpla se omite con
   un aviso. Como root ya no se honra el `AIO_EXTENSIONS_DIR` de
   pruebas.

8. **Payload portable firmado con la clave de releases**: el payload
   de integración se firma con la clave de releases del fork
   (`512197AC8B584AABC35B9B551DA24F7883FECFB4`), no con la primera
   clave del llavero (la del repositorio original), y tanto el
   instalador como el actualizador exigen esa huella al verificar la
   firma. El diálogo de instalación avisa además de que los
   componentes (helper, política Polkit y servicio systemd) quedan
   instalados aunque luego se elimine la aplicación.

## Lo que NO se ha tocado en este fork

- `ayusos-control-center/`: el código se deja como en la original,
  salvo la mejora de `ayusos_update.py` (disciplina APT con
  `--no-remove` y simulación previa, comprobar el retorno de Timeshift
  y quitar el gancho de test `AIO_TEST_AYUSOS_UPDATE`, commit `97bb449`,
  en `main`), la ruta de instalación de la extensión, que ahora es la
  `-2` para que la GUI del fork la descubra, y las referencias internas
  a la app, que ahora apuntan a las rutas `-2` para que el
  control-center del fork gestione la app del fork.

## Cómo probarlo sin tocar la original

No instalarlo todavía a ciegas. Pasos recomendados, en una máquina
de pruebas o una VM antes que en el sistema principal:

```bash
cd ~/workspace/aio-debian-gui-2
./scripts/build-deb.sh
# Revisar dist/aio-debian-gui-2_2.0.5_all.deb
# Instalar solo en pruebas:
sudo dpkg -i dist/aio-debian-gui-2_2.0.5_all.deb
aio-debian-gui-2
```

- La original sigue siendo `aio-debian-gui` y se puede seguir usando.
- La fuente APT del fork apunta a `AIO-Debian-GUI-2`, publicado en
  GitHub Pages (`https://julioayusoalende-hue.github.io/AIO-Debian-GUI-2`,
  rama `gh-pages`, metadatos firmados con la clave de releases del fork).
- Para desinstalar el fork sin tocar la original:
  `sudo apt remove aio-debian-gui-2`

## Publicación en GitHub (repo publicado el 2026-12-09)

1. ~~Crear en GitHub el repo `AIO-Debian-GUI-2` (vacío)~~ — hecho,
   y el fork está subido en `main` con los workflows incluidos.
2. ~~Crear la release v2.0.0~~ — hecho el 2026-12-09 (tag `v2.0.0`,
   marcada como Latest, con los dos `.deb`, `SHA256SUMS` y
   `SHA256SUMS.sig` firmadas con la clave de releases del fork).
3. ~~Configurar en ese repo los secretos `GPG_PRIVATE_KEY` y
   `GPG_KEY_ID` para firmar `SHA256SUMS`~~ — hecho el 2026-12-09.
4. ~~Publicar el repo APT del fork~~ — hecho el 2026-12-09
   (`publish-apt.yml`, rama `gh-pages`, GitHub Pages activo).

## Autenticación para subir cambios (desde 2026-12-09)

- Los tokens personales quedaron todos revocados/borrados; ya no se
  usa token para `git`.
- El acceso es por SSH con una clave de despliegue del repo
  (título «Muse VM - AiO Debian GUI 2», con escritura, solo para
  este repo). La privada vive en la VM (`~/.ssh/id_ed25519_aio2`).
- La VM solo permite SSH por el puerto 443 de GitHub
  (`ssh.github.com`) a través del proxy de salida, y el permiso
  `ssh` debe estar en «Preguntar» en los ajustes de Muse.
- El remoto usa el alias `github-aio2`:
  `git@github-aio2:julioayusoalende-hue/AIO-Debian-GUI-2.git`.
- Las operaciones de Actions (lanzar workflows, secretos) siguen
  haciéndose por la web de GitHub, no con `gh`.

## Estado de verificación

- No se ha ejecutado, compilado, instalado ni probado el código en
  este entorno. Solo se ha editado por texto y revisado por lectura.
- El test `scripts/test-updater.py` se actualizó para el nuevo flujo
  GPG, con la verificación simulada; no se ejecutó aquí.
