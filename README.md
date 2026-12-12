<div align="center">

<img src="package/usr/share/icons/hicolor/256x256/apps/aio-debian-gui-2.png" width="112" height="112" alt="Icono de AiO Debian GUI 2">

# AiO Debian GUI 2

### Tu sistema al día. El control, en tus manos.

Mantenimiento, diagnóstico y copias de configuración para **Debian y Ubuntu**, desde una interfaz gráfica GTK.

[![Estable](https://img.shields.io/github/v/release/julioayusoalende-hue/AIO-Debian-GUI-2?label=estable&color=C70036)](https://github.com/julioayusoalende-hue/AIO-Debian-GUI-2/releases/latest)
[![Formato DEB](https://img.shields.io/badge/formato-DEB-C70036)](#instalación)
[![Licencia](https://img.shields.io/badge/licencia-GPL--3.0-blue)](LICENSE)

**[Descargar estable](https://github.com/julioayusoalende-hue/AIO-Debian-GUI-2/releases/latest)** · **[Instalar](#instalación)** · **[Guía de uso](docs/guia-de-uso.md)** · **[Ver novedades](CHANGELOG.md)** · **[Qué cambia respecto a la original](README-FORK-2.md)**

</div>

---

## Un fork para probar mejoras sin tocar la original

AiO Debian GUI 2 es un fork de **AiO Debian GUI 1.6.19** creado para probar mejoras sin comprometer la app original, que sigue funcionando y se sigue manteniendo en su propio repositorio: [AIO-Debian-GUI](https://github.com/julioayusoalende-hue/AIO-Debian-GUI).

- **Co-instalable con la original**: paquete `aio-debian-gui-2`, binario `aio-debian-gui-2`, configuración en `~/.config/aio-debian-gui-2`. No entra en conflicto con `aio-debian-gui`.
- **AyusOS sigue incluyendo la app original**, no este fork.
- Mejoras respecto a la 1.6.19: verificación GPG de `SHA256SUMS` en las actualizaciones, la acción de Polkit del reloj exige administrador, la descarga de Ghostty ya no se presenta como verificada, y la actualización de AyusOS sigue la disciplina APT del núcleo (simulación previa, sin eliminaciones, huella del plan).

El detalle completo de los cambios está en [README-FORK-2.md](README-FORK-2.md).

## Menos comandos repetidos. Más claridad.

AiO reúne las tareas habituales de administración en una sola aplicación: eliges qué hacer, revisas las comprobaciones y sigues el resultado desde la interfaz. Las operaciones administrativas se autorizan mediante Polkit.

Puedes mantener el sistema, programar tareas, revisar problemas, gestionar aplicaciones y guardar la configuración de tus repositorios o de tu escritorio.

## Capturas de pantalla

![Configuración y mantenimiento de AiO Debian GUI 2](docs/capturas/mantenimiento-1.6.5.png)

![Acerca de AiO Debian GUI 2](docs/capturas/acerca-de-1.6.5.png)

<details>
<summary><strong>Gestor de software, Apps recomendadas, Backup, GRUB y Branding AyusOS</strong></summary>

| Gestor de software | Apps recomendadas |
| --- | --- |
| ![Gestor de software con paquetes DEB](docs/capturas/gestor-software-1.6.5.png) | ![Catálogo de aplicaciones recomendadas con opciones DEB y Flatpak](docs/capturas/apps-recomendadas-1.6.5.png) |
| **Backup** | **Ajustes de GRUB cargados** |
| ![Opciones para copiar y restaurar repositorios y ajustes](docs/capturas/backup-1.6.5.png) | ![Configuración de GRUB con los ajustes cargados](docs/capturas/grub-ajustes-cargados-1.6.5.png) |
| **Branding AyusOS** |  |
| ![Tema, color de acento, fondos y tema de arranque de AyusOS](docs/capturas/branding-ayusos-1.6.5.png) |  |

</details>

<details>
<summary><strong>Salud del sistema, detalles técnicos, novedades, preferencias y programación</strong></summary>

| Salud del sistema | Detalles técnicos |
| --- | --- |
| ![Panel Salud del sistema con comprobaciones preventivas](docs/capturas/diagnostico-1.6.5.png) | ![Detalles técnicos de la distribución, el hardware y el escritorio](docs/capturas/detalles-tecnicos-1.6.5.png) |
| **Novedades de la versión** | **Preferencias** |
| ![Ventana de novedades de AiO Debian GUI](docs/capturas/novedades-1.6.5.png) | ![Preferencias de idioma, apariencia e interfaz simple](docs/capturas/preferencias-1.6.5.png) |
| **Programación** |  |
| ![Configuración del mantenimiento automático y última ejecución](docs/capturas/programacion-1.6.5.png) |  |

</details>

## Qué puedes hacer

| Área | Funciones |
|---|---|
| **Mantenimiento** | Actualizar APT, limpiar caché y retirar dependencias innecesarias. Revisar la simulación de APT antes de continuar cuando requiere confirmación. |
| **Limpieza segura** | Apartado independiente para limpiar caché APT, papelera, miniaturas antiguas, registros de systemd, Flatpak sin uso y revisiones antiguas de Snap. |
| **Diagnóstico** | Consultar espacio, estado de APT/dpkg, actualizaciones, DKMS, servicios y necesidad de reinicio. Desde **Salud del sistema** puedes actualizar solo AiO sin ejecutar el mantenimiento completo. |
| **Programación** | Ejecutar mantenimiento diario, semanal o mensual mediante systemd y consultar próximas ejecuciones y resultados, incluso con AiO cerrado. |
| **Backup** | Copiar y restaurar repositorios APT y ajustes de GNOME o KDE Plasma. Acceder a Timeshift y Respaldos (Déjà Dup), con instalación opcional. |
| **Kernel y hardware** | Gestionar Backports de kernel/Mesa en Debian, volver a Stable y comprobar la instalación NVIDIA. Las tareas disponibles dependen de la distribución y la compatibilidad. |
| **Aplicaciones** | Instalar aplicaciones recomendadas en los formatos disponibles para cada una. En GNOME, instalar extensiones recomendadas desde una lista blanca. Actualizar Flatpak y, si está instalado, Snap. |
| **Terminal** | Usar Bash, consultar la salida de mantenimiento, copiar y pegar, y aplicar o restaurar el diseño incluido de Fastfetch. |
| **Preferencias** | Elegir español, inglés, francés o chino, apariencia clara u oscura y una interfaz simple. |

### Lo nuevo en la 2.0.6

- AppImage portátil: cada release estable incluye `aio-debian-gui-2_<versión>_x86_64.AppImage` con su `.zsync` para actualizaciones delta. La app detecta el formato y se actualiza sola verificando la firma GPG de `SHA256SUMS` antes de descargar la nueva versión. Funciona en Debian 13, Ubuntu 24.04 y posteriores sin instalar nada; en Debian 12 se sigue usando el DEB.
- CI: acciones actualizadas a Node 24 (checkout y upload-artifact a v7, download-artifact a v8); ya no hay avisos de Node.js 20 en desuso.

### Lo nuevo en la 2.0.5

- El helper privilegiado comprueba cada `helper.sh` de extensión antes de cargarlo: debe ser de root, no escribible por grupo ni otros y no ser un enlace simbólico. Como root ya no se honra el `AIO_EXTENSIONS_DIR` de pruebas.
- El payload portable de integración se firma con la clave de releases del fork y tanto el instalador como el actualizador exigen esa huella al verificarlo. El diálogo de instalación avisa de que los componentes quedan instalados aunque luego se elimine la aplicación.

### Lo nuevo en la 2.0.4

- La AppImage de Ghostty se descarga y se verifica automáticamente antes de abrirla: AiO comprueba su SHA-1 con el `.zsync` publicado en la misma release (el publicador no publica `.sha256`) y solo la guarda ejecutable en Descargas si el hash coincide.
- El control-center del fork gestiona la app del fork: helper, scheduler, configuración, schedules, passwordless, binario e icono apuntan a las rutas `-2`, así que probar el fork ya no toca el estado de la original.

### Lo nuevo en la 2.0.3

- La extensión AyusOS se instala en la ruta del fork (`/usr/lib/aio-debian-gui-2/extensions/ayusos/`), así que la GUI del fork la descubre sin depender del paquete original. En un Debian normal se descubre pero no se activa; las pestañas AyusOS solo aparecen en AyusOS.

### Lo nuevo en la 2.0.2

- La copia de la clave del navegador por Secret Service ya no viaja en texto plano: sesión cifrada con Diffie-Hellman y AES-128-CBC. Si el llavero no soporta la sesión cifrada, la operación falla en vez de enviar la clave sin cifrar.

### Lo nuevo en la 2.0.1

- La actualización de AyusOS (`ayusos_update.py`) sigue la disciplina APT del núcleo: comprobación de APT, simulación con `--no-remove`, bloqueo de planes que propongan eliminaciones, huella del plan verificada antes de instalar y verificación de la versión instalada.
- La instantánea de Timeshift solo se da por creada cuando termina correctamente; si falla, la actualización continúa y lo avisa.

### Lo nuevo en la 2.0.0

- Fork separado y co-instalable con la original: paquete, binario, configuración, Polkit y servicio systemd con nombres `-2`.
- Las actualizaciones por AppImage exigen `SHA256SUMS` **y** `SHA256SUMS.sig`, y la firma se verifica con `gpgv` contra el llavero del proyecto antes de confiar en ningún hash.
- La acción de Polkit del reloj (`es.aiodebian.gui2.reloj`) exige administrador.
- Ghostty ya no se abre como descarga verificada: se abre la página de releases y se avisa de comprobar el `.sha256` publicado.

[Consultar el historial completo →](CHANGELOG.md)

## Descargas

### Versión estable

**Recomendada para el uso habitual.** La última estable publicada es **2.0.6**, disponible como paquete **DEB** y **AppImage**, junto con `SHA256SUMS` y `SHA256SUMS.sig`.

**[Descargar la última estable →](https://github.com/julioayusoalende-hue/AIO-Debian-GUI-2/releases/latest)**

Cada release estable incluye además un AppImage portátil (`aio-debian-gui-2_<versión>_x86_64.AppImage`) con su archivo `.zsync` para actualizaciones delta. El canal Testing sigue siendo solo DEB.

### Versiones testing

Las pruebas se publican por separado como preversiones. Incluyen los cambios en desarrollo y pueden contener errores.

**[Consultar las publicaciones testing →](https://github.com/julioayusoalende-hue/AIO-Debian-GUI-2/releases?q=testing&expanded=true)**

En el paquete DEB, selecciona **Testing** en **Preferencias → Canal de actualizaciones** y usa **Buscar actualizaciones** para consultar el repositorio firmado de pruebas. También puedes descargar las preversiones desde GitHub. Si vuelves a **Estable**, AiO esperará a una versión estable más reciente que la instalada.

## Instalación

Compatible con **Debian 12 o superior** y **Ubuntu 24.04/26.04 LTS y 26.10**. Necesita una sesión gráfica; la programación utiliza systemd. Algunas tareas son específicas de cada distribución.

### Opción recomendada: repositorio APT del fork

El fork publica su propio repositorio APT firmado en GitHub Pages. Para añadirlo:

```bash
sudo curl -fsSL -o /usr/share/keyrings/aio-debian-gui-2.gpg https://julioayusoalende-hue.github.io/AIO-Debian-GUI-2/aio-debian-gui-2.gpg
printf '%s\n' 'Types: deb' 'URIs: https://julioayusoalende-hue.github.io/AIO-Debian-GUI-2' 'Suites: stable' 'Components: main' 'Architectures: all' 'Signed-By: /usr/share/keyrings/aio-debian-gui-2.gpg' | sudo tee /etc/apt/sources.list.d/aio-debian-gui-2.sources
sudo apt update
sudo apt install -y aio-debian-gui-2
```

### Opción portátil: AppImage

Descarga `aio-debian-gui-2_<versión>_x86_64.AppImage` desde la [última release estable](https://github.com/julioayusoalende-hue/AIO-Debian-GUI-2/releases/latest), dale permiso de ejecución y ejecútalo:

```bash
chmod +x aio-debian-gui-2_2.0.6_x86_64.AppImage
./aio-debian-gui-2_2.0.6_x86_64.AppImage
```

Funciona en Debian 13 o superior y Ubuntu 24.04 o superior (x86_64) sin instalar nada. La app se actualiza sola desde su propio menú, verificando la firma GPG de `SHA256SUMS` antes de descargar la nueva versión. Las operaciones que necesitan privilegios piden la contraseña con el diálogo genérico de Polkit; para la integración completa con el sistema (ayudante, acción Polkit y servicio systemd), la propia app ofrece instalarla desde su menú. El centro de control de AyusOS sigue siendo solo DEB.

### Opción alternativa: instalar el DEB de la release

Abre la [última release estable](https://github.com/julioayusoalende-hue/AIO-Debian-GUI-2/releases/latest) y descarga el archivo `.deb`. Abre un terminal en la carpeta donde lo guardaste.

Para la versión 2.0.6:

```bash
sudo apt install ./aio-debian-gui-2_2.0.6_all.deb
```

APT instala las dependencias y el paquete configura el repositorio firmado del proyecto para futuras actualizaciones.

### Abre AiO Debian GUI 2

Búscalo en el menú de aplicaciones o ejecuta, como tu usuario habitual:

```bash
aio-debian-gui-2
```

Las tareas que lo necesitan solicitan autorización administrativa desde la aplicación.

<details>
<summary><strong>Comprobar la integridad de la descarga</strong></summary>

Descarga `SHA256SUMS` y `SHA256SUMS.sig` de la misma release y colócalos junto al DEB. Desde esa carpeta, con el llavero del proyecto (descargable en https://julioayusoalende-hue.github.io/AIO-Debian-GUI-2/aio-debian-gui-2.gpg, o en `/usr/share/keyrings/aio-debian-gui-2.gpg` si ya instalaste el paquete):

```bash
gpgv --keyring aio-debian-gui-2.gpg SHA256SUMS.sig SHA256SUMS
sha256sum -c --ignore-missing SHA256SUMS
```

La firma debe ser válida con la clave de releases del fork (huella `512197AC8B584AABC35B9B551DA24F7883FECFB4`) y el archivo descargado debe aparecer con resultado correcto antes de instalarlo.

</details>

Para desinstalar el fork sin tocar la original:

```bash
sudo apt remove aio-debian-gui-2
```

## Actualizaciones

Usa **Menú → Buscar actualizaciones**, tu gestor de paquetes o estos comandos para actualizar únicamente AiO Debian GUI 2:

```bash
sudo apt update
sudo apt install --only-upgrade aio-debian-gui-2
```

Cierra y vuelve a abrir la aplicación para cargar la versión nueva. El paquete utiliza la época Debian `1:` para permitir la actualización desde la numeración anterior; no necesitas añadirla al nombre del archivo descargado.

## Antes de empezar

- **Revisa la selección y las advertencias.** Los cambios de kernel, Mesa, repositorios o controladores merecen una copia de seguridad previa.
- **La programación tiene límites.** No programa cambios de kernel, controladores o repositorios; no enciende un equipo apagado ni reinicia automáticamente. `autoremove` es opcional y no viene seleccionado por defecto; si lo añades, APT eliminará paquetes que considere dependencias huérfanas sin pedir confirmación durante la ejecución programada.
- **NVIDIA se instala solo cuando se puede verificar la compatibilidad.** La comprobación del módulo DKMS no sustituye la prueba de funcionamiento después de reiniciar. Secure Boot activo o desconocido requiere preparación manual de la firma DKMS/MOK.
- **La autorización sin contraseña es opcional.** Está desactivada inicialmente y reduce la protección de la cuenta si se habilita.

El diagnóstico puede pedir autorización para renovar los índices APT. Si se cancela o falla esa actualización, lo indica y no presenta las lecturas como actualizadas.

## Guías

| Necesitas… | Consulta |
|---|---|
| Guardar y restaurar fuentes y claves APT | [Copias de repositorios](docs/guia-de-uso.md#copiar-y-restaurar-repositorios-apt) |
| Conservar ajustes, extensiones, paneles y widgets | [Copias de GNOME y KDE Plasma](docs/guia-de-uso.md#copiar-y-restaurar-ajustes-del-escritorio) |
| Entender horarios y permisos | [Programación y permisos](docs/guia-de-uso.md#programación-y-permisos) |
| Saber qué limpia la tarea de Snap | [Mantenimiento de Snap](docs/guia-de-uso.md#mantenimiento-de-snap) |

## Desarrollo y colaboración

```bash
git clone https://github.com/julioayusoalende-hue/AIO-Debian-GUI-2.git
cd AIO-Debian-GUI-2
./scripts/check.sh
```

Las comprobaciones gráficas requieren PyGObject, GTK 3, VTE y una pantalla disponible o virtual. El entorno de CI está definido en los [workflows](.github/workflows).

- [Guía de contribución](CONTRIBUTING.md): entorno, tests, estilo, flujo de trabajo, i18n, accesibilidad, empaquetado, GPG.
- [Claves GPG y verificación](docs/gpg.md): firmar y comprobar paquetes DEB, repositorio APT e integración host.
- [Qué cambia respecto a la original](README-FORK-2.md): tabla de diferencias, mejoras aplicadas y estado de verificación del fork.
- [Comunicar un problema](https://github.com/julioayusoalende-hue/AIO-Debian-GUI-2/issues): incluye versión de AiO, distribución, escritorio y pasos para reproducirlo. Retira credenciales de los registros antes de compartirlos.
- [Historial de cambios](CHANGELOG.md).

<details>
<summary><strong>Cómo se numeran las versiones testing</strong></summary>

Cada cambio en `testing` que supera las comprobaciones publica una preversión sin modificar `main` ni el repositorio APT estable. Parte de la siguiente versión respecto a la última estable: por ejemplo, tras `1.1.1`, `1.1.3~testing.N.INTENTO`.

El contador se aplica al paquete construido. Debian considera esa preversión anterior a `1.1.3`. La publicación estable se realiza por separado, sin arrastrar el contador.

</details>

---

Desarrollado por **Julio Ayuso** · [GNU GPL v3 o posterior](LICENSE) · Sin garantía.

Fork de [AiO Debian GUI](https://github.com/julioayusoalende-hue/AIO-Debian-GUI) 1.6.19. Proyecto independiente del script de consola [aio-debian](https://github.com/julioayusoalende-hue/aio-debian).
