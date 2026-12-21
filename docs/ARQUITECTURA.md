# Arquitectura de LUCIUS

> Fase 0 · Génesis — entregable 3. Última revisión: 21-12-2026.

LUCIUS se organiza en siete capas. Cada capa solo depende de la que tiene debajo, y Uriel, arriba del todo, actúa sobre las demás a través de herramientas MCP y con permiso. Lo que reutilizamos de proyectos existentes (upstream) lo personalizamos; lo que es propio de LUCIUS aparece en dorado.

## Diagrama por capas

```mermaid
flowchart BT
    subgraph HW["1 · Hardware"]
        hw_cpu["CPU x86-64 · UEFI"]
        hw_gpu["GPU AMD · Intel · NVIDIA"]
        hw_sec["Secure Boot · TPM 2.0"]
        hw_io["Audio · red · USB<br/>periféricos"]
    end

    subgraph KR["2 · Kernel Linux"]
        k_boot["Arranque<br/>shim · GRUB"]
        k_kernel["Kernel Linux<br/>de Fedora"]
        k_drv["Controladores<br/>amdgpu · i915/xe · NVIDIA"]
        k_mem["Memoria y CPU<br/>zram · MGLRU · sched_ext"]
        k_fs["Almacenamiento<br/>composefs · Btrfs · LUKS2"]
    end

    subgraph SV["3 · Servicios"]
        s_systemd["systemd"]
        s_bootc["bootc"]
        s_pw["PipeWire · Coro"]
        s_gfx["Mesa · Vulkan"]
        s_net["NetworkManager<br/>BlueZ"]
        s_portal["Portales XDG"]
        s_power["Energía<br/>tuned"]
        s_guard["Guardián<br/>servicios"]
    end

    subgraph ET["4 · Éter y KWin"]
        e_kwin["KWin<br/>Wayland"]
        e_eter["Éter<br/>efectos y animaciones"]
        e_deco["Decoración Áurea"]
        e_xw["Xwayland"]
    end

    subgraph DS["5 · Escritorio LUCIUS"]
        d_cenit["Cénit"]
        d_nimbo["Nimbo"]
        d_lux["Lux"]
        d_mos["Mosaicos"]
        d_cc["Centro de control<br/>y notificaciones"]
        d_login["Inicio de sesión<br/>y bloqueo"]
        d_bien["Bienvenida"]
    end

    subgraph AP["6 · Apps y Estudios"]
        a_sys["Apps Áurea<br/>Arca · Ajustes · Monitor"]
        a_est["Estudios"]
        a_flat["Flatpak<br/>Flathub"]
        a_dev["Distrobox<br/>Homebrew"]
        a_pte["Puente<br/>Proton · Wine · VM"]
    end

    subgraph UR["7 · Uriel"]
        u_panel["Panel y voz"]
        u_d["urield<br/>host MCP"]
        u_prov["Proveedores<br/>locales · nube gratuita"]
    end

    HW --> KR --> SV --> ET --> DS --> AP --> UR

    classDef propio fill:#F8EBC8,stroke:#8A6A1F,stroke-width:2px,color:#1B1A2B
    class s_guard,e_eter,e_deco,d_cenit,d_nimbo,d_lux,d_mos,d_cc,d_login,d_bien,a_sys,a_est,a_pte,u_panel,u_d,u_prov propio
```

Leyenda: los nodos en dorado son propios de LUCIUS (aunque se apoyen en piezas de KDE, Wine o systemd); el resto son proyectos upstream que configuramos.

## Uriel actúa sobre el sistema

```mermaid
flowchart LR
    tu(["Tú"]) -->|"texto o voz"| panel["Panel de Uriel"]
    panel <-->|"D-Bus"| urield["urield<br/>bucle del agente<br/>host MCP"]
    urield <--> permisos["Permisos<br/>y bitácora"]
    urield <-->|"en tu red"| local["Modelos locales<br/>Ollama · llama.cpp"]
    urield -.->|"HTTPS, opcional"| nube["Nube gratuita<br/>Gemini · OpenRouter"]
    urield -->|"MCP"| m_win["Ventanas<br/>y escritorios"]
    urield -->|"MCP"| m_apps["Apps<br/>y Estudios"]
    urield -->|"MCP"| m_cfg["Ajustes, red<br/>y energía"]
    urield -->|"MCP"| m_files["Archivos<br/>Arca"]
    urield -->|"MCP"| m_guard["Guardián, Edén<br/>y Misiones"]
    urield -.->|"MCP"| m_ext["Servidores<br/>de terceros"]
```

El bucle del agente se ejecuta en el PC. Por eso Uriel puede cambiar de proveedor sin perder sus herramientas, y por eso cada acción pasa por los permisos y queda en la bitácora antes de tocar el sistema.

## Componentes, en una frase

«Origen» indica si el componente es upstream (lo configuramos) o propio (lo construimos). «Fase» es cuándo lo personalizamos o lo construimos.

### 1 · Hardware

| Componente | Qué hace | Origen | Fase |
|---|---|---|---|
| CPU x86-64 con UEFI | Ejecuta todo el sistema, desde un PC de 2014 hasta una estación de trabajo. | — | 1 |
| GPU AMD, Intel o NVIDIA | Dibuja la interfaz y acelera video, juegos e IA; Vulkan es el mínimo de los perfiles con efectos. | — | 1 |
| Secure Boot y TPM 2.0 | Garantizan que solo arranca software firmado y desbloquean el disco cifrado. | — | 1 · 6 |
| Audio, red, USB y periféricos | Interfaces de audio, Wi-Fi, Bluetooth, tabletas gráficas, MIDI y mandos. | — | 1 · 4 |

### 2 · Kernel Linux

| Componente | Qué hace | Origen | Fase |
|---|---|---|---|
| Arranque (shim y GRUB) | Carga el kernel firmado y ofrece en el menú las versiones anteriores del sistema. | Upstream | 1 |
| Kernel Linux de Fedora | Reparte CPU y memoria y habla con el hardware; Fedora lo mantiene firmado y al día. | Upstream | 1 |
| Controladores | amdgpu, i915/xe y nouveau vienen en el kernel; NVIDIA llega como módulo firmado aparte. | Upstream | 1 |
| Memoria y planificación de CPU | zram, MGLRU y los planificadores sched_ext mantienen la interfaz fluida bajo carga. | Upstream | 1 · 7 |
| Almacenamiento | La raíz del sistema es inmutable y verificable (composefs); la carpeta personal va en Btrfs con instantáneas y cifrado LUKS2. | Upstream | 1 · 6 |

### 3 · Servicios

| Componente | Qué hace | Origen | Fase |
|---|---|---|---|
| systemd | Arranca y vigila los servicios y reparte prioridades con slices, como las clases QoS de macOS. | Upstream | 1 · 7 |
| bootc | Descarga la imagen completa del sistema, la instala de una pieza y permite volver a la anterior. | Upstream | 1 |
| PipeWire (Coro) | Lleva el audio y el video con baja latencia y es compatible con JACK y PulseAudio. | Upstream | 1 · 4 |
| Mesa y Vulkan | Implementan OpenGL y Vulkan para el compositor, las apps y los juegos. | Upstream | 1 |
| NetworkManager y BlueZ | Gestionan Wi-Fi, Ethernet, VPN y Bluetooth. | Upstream | 1 |
| Portales XDG | Dan a las apps aisladas acceso controlado a archivos, pantalla, cámara y micrófono. | Upstream | 1 · 6 |
| Energía (tuned) | Aplica perfiles de energía y rendimiento, y los Estudios pueden cambiarlos. | Upstream | 1 · 4 |
| Guardián (servicios) | Coordina el cortafuegos, las instantáneas y las copias de seguridad. | Propio sobre upstream | 6 |

### 4 · Éter y KWin

| Componente | Qué hace | Origen | Fase |
|---|---|---|---|
| KWin (Wayland) | Compone cada fotograma y gestiona las ventanas, con HDR, VRR y escalado fraccional. | Upstream | 1 |
| Éter | Añade los efectos y las animaciones con muelles de Áurea (Ascensión, Rayo, Pluma, Halo y Respiración) sobre KWin. | Propio | 2 |
| Decoración Áurea | Dibuja los bordes de las ventanas y las tres luces: oro rosa, champán y celeste. | Propio | 1 · 2 |
| Xwayland | Ejecuta las apps X11 antiguas dentro de la sesión Wayland. | Upstream | 1 |

### 5 · Escritorio LUCIUS

| Componente | Qué hace | Origen | Fase |
|---|---|---|---|
| Cénit | Barra superior con el menú global de la app activa, el estado del sistema y el halo de Uriel. | Propio sobre Plasma | 1 · 2 |
| Nimbo | Dock flotante con indicadores de halo, pilas de carpetas y ocultación inteligente. | Propio sobre Plasma | 1 · 2 |
| Lux | Búsqueda universal y paleta de comandos (Super + Espacio). | Propio sobre KRunner | 2 |
| Mosaicos | Distribuye las ventanas en rejillas al pasar el cursor sobre «maximizar». | Propio sobre KWin | 2 |
| Centro de control y notificaciones | Interruptores rápidos, brillo, volumen, concentración y avisos agrupados. | Propio sobre Plasma | 2 |
| Inicio de sesión y bloqueo | Pantalla de acceso y de bloqueo con la hora grande sobre el cielo desenfocado. | Propio sobre Plasma Login Manager, el gestor de Fedora 45 | 1 |
| Bienvenida | Asistente del primer arranque: idioma, red, «¿vienes de Mac o de Windows?», Estudios e IA. | Propio | 2 |

### 6 · Apps y Estudios

| Componente | Qué hace | Origen | Fase |
|---|---|---|---|
| Apps Áurea | Arca, Ajustes, Monitor, Terminal, Vista, Notas, Captura, Edén y Guardián con el mismo diseño. | Propio (o KDE con tema) | 2 · 6 |
| Estudios | Instalan y quitan con un clic las apps, los ajustes y los flujos de cada especialidad. | Propio | 4 |
| Flatpak (Flathub) | Formato principal de apps, aisladas del sistema y actualizables aparte. | Upstream | 1 |
| Distrobox y Homebrew | Entornos de desarrollo de cualquier distribución y herramientas de terminal sin tocar el sistema. | Upstream | 1 |
| Puente | Abre .exe y .msi con Proton o Wine y, si no basta, con una máquina virtual de Windows integrada. | Propio sobre Wine y umu | 5 |

### 7 · Uriel

| Componente | Qué hace | Origen | Fase |
|---|---|---|---|
| Panel y voz | Interfaz de cristal con respuestas en streaming, tarjetas de acción y voz local. | Propio | 3 |
| urield | Servicio de usuario que ejecuta el bucle del agente y aloja los servidores MCP del sistema. | Propio | 1 · 3 |
| Proveedores | Capa común para los modelos locales (por defecto) y la nube gratuita opcional, con la guardia de coste ([ADR-004](adr/ADR-004-uriel-coste-cero.md)). | Propio | 1 · 3 |
| Custodio | Complemento de KWin con la ruta de confianza: input físico frente a emulado, pausa, Stop, indicador y diálogos de confirmación ([ADR-005](adr/ADR-005-custodio.md)). | Propio sobre KWin | 2 |

El [plan del asistente](asistente/PLAN.md), aprobado el 21-12-2026, concreta esta capa: Uriel lee la pantalla por el árbol de accesibilidad, mantiene una copia viva que se actualiza sola, actúa en tiempo real y funciona a coste cero. Sus fases A1 y A2 avanzan en paralelo con la Fase 1.

## Principios que esta arquitectura protege

- **La interfaz no se traba.** El compositor y la app en primer plano tienen prioridad mediante slices de systemd; los trabajos pesados van en segundo plano.
- **El sistema siempre arranca.** La raíz es inmutable y cada actualización es una imagen completa con vuelta atrás.
- **Lo pesado es opcional.** El sistema base no incluye ningún Estudio; cada Estudio se instala y se quita sin dejar restos.
- **La IA no actúa sin permiso.** Uriel solo actúa mediante herramientas declaradas, con permisos por categoría y una bitácora.
