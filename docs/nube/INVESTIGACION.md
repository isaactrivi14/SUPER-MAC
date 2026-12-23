# LUCIUS en una VM en la nube: investigación (22-12-2026)

> La hizo un subagente de Claude Code para el [plan](PLAN.md).

Solo he leído. No he creado cuentas, no he usado credenciales y no he publicado nada.

**Cómo leí las fuentes.** La red de esta sesión no abre docs.github.com ni github.blog, y el entorno pide no probar más webs. Por eso:
- **D**: documento leído entero, en raw.githubusercontent.com o en el repositorio.
- **B**: solo el resultado del buscador, sin abrir la página.

Para comprobar las B directamente hay que permitir esos dominios en la configuración de red de la sesión. Todas las fuentes se leyeron el 22-12-2026 y están en la tabla del final.

## Conclusión

- **GitHub Actions no sirve para usar el escritorio.** Los términos en vigor lo prohíben aunque sea para hacer pruebas [G8].
- **Ruta recomendada, a coste cero:**
  - la prueba gratuita de Google Cloud: 300 USD durante 90 días, sin cobros automáticos [C1];
  - una VM e2-standard-4 (4 vCPU y 16 GB) con LUCIUS, desde una imagen GCE que genera la CI;
  - KRDP en una variante de prueba de la imagen;
  - acceso desde el PC y el móvil por Tailscale, sin abrir puertos.
- **Claude Code no puede hacerlo todo.** Sí hace la variante, el workflow, los scripts y la verificación con capturas. El responsable crea la cuenta con tarjeta, ejecuta una orden en Cloud Shell, instala las apps cliente y aprueba.
- **Riesgo técnico principal:** KRDP necesita una sesión ya iniciada y una salida de vídeo. Sin GPU, codifica el vídeo en la CPU. No está probado en GCP.

## 1. Ejecutores de GitHub (repositorio privado, plan Free)

| Dato | Valor | Fuente |
|---|---|---|
| Ejecutor Linux x64 (`ubuntu-24.04`) | 2 CPU, 8 GB de RAM y 14 GB de SSD. En repositorios públicos: 4 CPU y 16 GB | G1 (D) |
| `/dev/kvm` | Sí: «GitHub-hosted Linux runners support hardware acceleration for Android SDK tools», y desde el 02-04-2024 también en los de 2 vCPU. En LUCIUS ya funciona: la VM va con «UEFI, KVM, 2 CPU y 4 GB», sobre un AMD EPYC 7763 | G2 (D), G3 (B), P1 |
| Tiempo | 6 h por trabajo, 35 días por ejecución y 20 trabajos a la vez | G4 (D) |
| Minutos | 12 USD de cómputo incluido al mes, unos 2000 min de Linux a 0,006 USD/min. Cada construcción de LUCIUS con prueba de arranque gastaba unos 45 min al escribir esto; desde el 23-12-2026, unos 25 | G5 (D), P1 |
| Almacenamiento | 500 MB compartidos entre artefactos y Packages; lo que pase, a 0,25 USD por GB y mes. Sin método de pago, se bloquea al llegar al límite | G5, G7 (D) |
| ghcr.io | Imágenes de contenedor, privadas incluidas: «currently free», con un mes de aviso antes de cambiar | G6 (D) |

> «Actions should not be used for: […] Use as a remote desktop or to provision remote desktop services headless or otherwise; […] If using GitHub-hosted runners, any other activity unrelated to the production, testing, deployment, or publication of the software project associated with the repository where GitHub Actions are used.» «Misuse of GitHub Actions may result in termination of jobs, restrictions in your ability to use GitHub Actions, disabling of repositories […], or in some cases, suspension or termination of your GitHub account.»
>
> Términos adicionales de GitHub, en vigor desde el 27-08-2026 [G8].

**Mi lectura (no es una respuesta de GitHub):**
- QEMU con noVNC y un túnel en el ejecutor es un escritorio remoto, así que queda prohibido.
- Una sesión SSH para depurar la propia CI (upterm) no es un escritorio remoto y cuenta como «testing».
- Codespaces no tiene la cláusula del escritorio remoto, solo «development or testing» [G8]. Da 120 h al mes, que son 30 h en una máquina de 4 núcleos [G9]. No sé si tiene KVM.

| Túnel | Coste y cuenta | Licencia | Notas |
|---|---|---|---|
| Cloudflare Quick Tunnel (`trycloudflare.com`) | Gratis, sin cuenta [T1 (B)] | `cloudflared`: Apache-2.0 [T2] | URL aleatoria y temporal; 200 peticiones a la vez; sin SSE [T1 (B)] |
| Tailscale | Plan Personal gratis: 6 usuarios, uso no comercial; necesita cuenta [T5 (B)] | La acción `tailscale/github-action`: BSD-3; la coordinación la lleva el servicio de Tailscale [T5] | Apps para Windows, Android e iOS; para Fedora, repositorio dnf propio [T5 (B)] |
| upterm (`owenthereal/action-upterm`) | Gratis, con el servidor público `uptermd.upterm.dev` | Apache-2.0 | Solo SSH; `limit-access-to-actor: true` [T4] |
| tmate (`mxschmitt/action-tmate`) | Gratis | MIT | Los servidores públicos cerraron en julio de 2025: solo funciona con un servidor propio [T3] |
| noVNC (cliente VNC en el navegador) | Gratis | MPL-2.0 [T6] | — |

## 2. Máquinas virtuales en la nube

| Proveedor | Oferta gratuita | Tarjeta | ¿Cobra solo? |
|---|---|---|---|
| Google Cloud | Prueba: 300 USD en 90 días, sin GPU y con un máximo de 8 núcleos a la vez (este límite sale de los términos archivados de 2025). Siempre gratis: una e2-micro en us-west1, us-central1 o us-east1, y 30 GB-mes de disco estándar [C1, C2, C3] | Sí, para verificar la identidad [C1] | No, solo si pasas a una cuenta de pago. Al acabar, la cuenta de prueba se cierra y hay 30 días de gracia [C1] |
| Azure | 200 USD en 30 días; 12 meses de servicios; 750 h siempre gratis de B1s, B2pts v2 (Arm) y B2ats v2 [A1]. La prueba no admite aumentos de cuota (unas 4 vCPU, según un moderador) [A2] | Sí, de crédito o débito (no de prepago), y un teléfono [A1] | No, salvo que pases a pago por uso [A1] |
| AWS (cuentas desde el 15-07-2025) | Hasta 200 USD en créditos. El plan Free dura 6 meses o hasta gastarlos. Tipos elegibles: t3.micro y t3.small, t4g.micro y t4g.small, c7i-flex.large y m7i-flex.large [W1] | Sin verificar | En el plan Free, no. Al acabar hay que pasar a Paid en 90 días o se borra la cuenta [W2] |
| Oracle | Siempre gratis: Ampere A1, que es **Arm**: 3000 OCPU-h y 18 000 GB-h al mes según la documentación. InfoQ informa de un recorte a 2 OCPU y 12 GB desde el 15-06-2026. En x86, dos VM.Standard.E2.1.Micro. 200 GB de disco [O1] | Sin verificar | Sin verificar |
| Otras | No encontré ninguna VM x86 de 4 vCPU y 16 GB gratis para siempre. Cloud Shell sale gratis según el buscador (5 GB y 50 h a la semana): sirve para lanzar órdenes, no para el escritorio [C9] | — | — |

| Proveedor | Virtualización anidada (no hace falta para instalar LUCIUS) | Pantalla o consola | Importar una imagen propia | 4 vCPU/16 GB, por hora |
|---|---|---|---|---|
| Google Cloud | Según la serie de máquina; solo KVM [C4] | Pantalla virtual gratis y capturas con `gcloud compute instances get-screenshot`. No encontré una consola gráfica interactiva [C5] | Un `disk.raw` dentro de un `.tar.gz` (`--format=oldgnu`), subido a Cloud Storage y convertido en imagen. Pide 2–3 veces el tamaño del disco en espacio temporal [C6] | e2-standard-4: ~0,134 USD, en us-central1 [C7 (B), calculadoras de terceros] |
| Azure | Dv5 y Dsv5 [A3] | Bastion Developer es gratis, pero con Linux solo da SSH. El RDP a Linux empieza en el nivel Standard, de pago [A7] | VHD fijo alineado a 1 MiB, subido a un disco gestionado (`az disk create --for-upload` y AzCopy) [A5]. Necesita cloud-init, el agente de Azure o un «report ready» propio [A6] | D4s v5 ~0,192; D4as v5 ~0,172, en East US [A4 (B), terceros] |
| AWS | Desde 02-2026 en C8i, M8i y R8i; desde 06-2026 también en C7i, M7i, R7i y las flex [W3] | Sin verificar | AMI: bootc-image-builder la sube y la registra con `--aws-ami-name`, `--aws-bucket` y `--aws-region`. Hace falta un bucket S3 creado y el rol `vmimport` [W5] | m7i-flex.xlarge ~0,19, en us-east-1 [W4 (B), terceros]. Seguramente fuera del plan Free (sin verificar) |
| Oracle | Sin verificar | Consola VNC por un túnel SSH, «solo para resolver problemas» [O3] | QCOW2 o VMDK, en modo paravirtualizado o emulado [O2] | Sin verificar. LUCIUS es x86_64: A1 no sirve sin una variante aarch64, y las Micro se quedan cortas |

## 3. Instalar una imagen bootc en una VM de la nube

**a) Sobre una VM estándar** (Fedora o CentOS Stream con Podman), como root:

```bash
# Imagen privada: antes, podman login ghcr.io con un token de solo lectura
podman run --rm --privileged -v /dev:/dev \
  -v /var/lib/containers:/var/lib/containers -v /:/target \
  --pid=host --security-opt label=type:unconfined_t \
  ghcr.io/PROPIETARIO/lucius-nube:ETIQUETA \
  bootc install to-existing-root --acknowledge-destructive --cleanup \
  --root-ssh-authorized-keys /target/root/.ssh/authorized_keys
reboot
# Versión interactiva: system-reinstall-bootc ghcr.io/PROPIETARIO/lucius-nube:ETIQUETA
```

Requisitos y advertencias:
- **Qué cambia en el disco** [B1, B2]:
  - `/boot` y el ESP se rehacen;
  - el sistema anterior queda en `/sysroot`;
  - `/etc` no se migra;
  - `--cleanup` borra lo anterior en el primer arranque;
  - el núcleo nuevo tiene que leer el sistema de archivos raíz que ya hay.
- **SSH:** la opción de arriba copia las claves autorizadas de root, pero no las claves de host. Si `/var/lib/cloud` sobrevive, cloud-init puede saltarse su generación [B1]. `system-reinstall-bootc` pide las claves y está pensado para «take over» VMs de la nube [B3]. En GCP, la clave SSH que se usa por defecto caduca pronto: hay que usar una permanente o se pierde el acceso [B4 (B)].
- **Lo que le falta a LUCIUS para la nube:** solo la capa de prueba (`tests/vm/Containerfile`) activa `sshd` [P1], y la imagen no parece traer agentes de la nube (sin comprobar). La variante para la nube tiene que activar `sshd`, traer el usuario y leer la clave. Sin agente, las claves de los metadatos no se aplican solas (sin verificar).
- **Red:** depende del DHCP de NetworkManager. Sin probar en la nube.
- **Imagen privada:** `bootc upgrade` necesitará la credencial dentro de la VM (`--run-fetch-check` lo avisa) [B2].
- **Disco:** la imagen ocupa 8,5 GB [P1]. Calculo 40 GB o más (estimación).

**b) bootc-image-builder** (el código está ahora en osbuild/image-builder [B5]):

| `--type` | Salida | Cómo se lleva a la nube |
|---|---|---|
| `gce` | Imagen de Compute Engine [B5, B7 (B)] | Se sube a Cloud Storage y se crea con `gcloud compute images create NOMBRE --source-uri gs://… --guest-os-features=UEFI_COMPATIBLE` [C6] |
| `ami` | AMI | La herramienta la sube y la registra con las opciones `--aws-*` [W5] |
| `vhd` | `vpc/disk.vhd` [B6] | Azure: VHD fijo, alineado a 1 MiB, en un disco gestionado [A5] |
| `qcow2`, `raw`, `vmdk` | `qcow2/disk.qcow2`, `image/disk.raw` [B6] | Oracle importa QCOW2 y VMDK [O2]; el raw sirve para GCP dentro de un tar.gz [C6] |
| `anaconda-iso` | Instalador desatendido [B5 (B)] | Para el PC (hito M4), no para la nube |

La acción oficial de bootc-image-builder avisa: «Only non-cloud types are currently tested» [B6]. No he medido tamaños ni tiempos. La CI generaba el qcow2 dentro de los ~45 min de cada construcción [P1]. Desde el 23-12-2026 ya no lo usa: instala la imagen en un disco en bruto con su propio bootc, en 6 a 8 min ([`tests/vm/make-disk.sh`](../../tests/vm/make-disk.sh)).

**c) Documentación:**
- Fedora bootc tiene guías para GCP y AWS con `to-existing-root` [B4, B9 (B)]. La de GCP dice que bootc-image-builder todavía no genera imágenes para GCP, lo que choca con el tipo `gce`: probablemente está desfasada.
- La plantilla `image-template` de Universal Blue trae `build-disk.yml`: ISO, qcow2 y raw con bootc-image-builder, que se suben a S3 con rclone o quedan como artefacto. No tiene nada específico para nubes [B8].

## 4. Escritorio remoto: Plasma 6 en Wayland, sin GPU

| Tema | KRDP |
|---|---|
| Paquete | `krdp` (y `krdp-libs`). El grupo de KDE de Fedora lo preinstaló en el spin y en Kinoite 41 (incidencia cerrada) [K5 (B)]. En LUCIUS hay que comprobarlo con `rpm -q krdp` en la CI |
| Versión mínima | Plasma 6.1, de junio de 2024 [K4 (B)] |
| Cómo se activa | Preferencias del sistema › Escritorio remoto (en 6.8 está en «Red»). Ahí se elige: interruptor, arranque con la sesión, usuarios y contraseñas, puerto (3389, y escucha en 0.0.0.0), calidad y certificado (por defecto, uno autofirmado). Desde la consola: `kwriteconfig6 --file krdpserverrc --group General --key SystemUserEnabled true` y `systemctl --user enable --now app-org.kde.krdpserver.service` [K1] |
| Sesión | Necesita una sesión iniciada. La solución es el inicio automático en SDDM o en Plasma Login Manager, que deja la sesión desbloqueada [K1, K2]. Para Plasma Login Manager, la wiki de Arch indica un bloque `[Autologin]` en `/etc/plasmalogin.conf.d/` [K11 (B)] |
| Pantalla | Modos `SharedAccess` (el de por defecto), `RemoteAccess` y `AdditionalDisplay`, con `--mode` [K1, K3]. Hay informes de que no conecta si no hay pantalla [K7 (B)] |
| Rendimiento sin GPU | Solo usa H.264 (la extensión Graphics Pipeline). Por hardware, solo con VAAPI; si no, por software (libx264 u openh264) [K1, K3]. Hay fallos abiertos de memoria con la codificación por software y con llvmpipe [K6 (B)]. No está medido |
| Clientes | Windows: Conexión a Escritorio remoto (`mstsc`), FreeRDP, Remmina y Thincast. Móvil: «Windows App», que sustituyó a Escritorio remoto en iOS y Android. El README de desarrollo dice que funciona; el de 6.8 decía que el cliente antiguo de Android no activaba H.264 [K1, K2, K12 (B)] |

**Alternativas a KRDP:**
- **krfb:** es un servidor VNC pensado para la sesión X11. En Wayland tiene fallos y pide confirmar a mano el control remoto [K9].
- **xrdp:** no hay sesión X11 que usar, porque Plasma 6.8 es solo Wayland y la 6.7 fue la última con X11 [K8 (B)].
- **wayvnc:** «Gnome, KDE and Weston are not supported» [K10].
- **Consolas de los proveedores:** GCP da capturas, Oracle un VNC por SSH y Azure Bastion RDP de pago [C5, O3, A7]. Sirven para ver que arranca, no para trabajar.

## 5. Recomendación

### Ruta principal: prueba gratuita de Google Cloud

| # | Paso | Quién |
|---|---|---|
| 1 | Crear la cuenta con la prueba (la tarjeta solo verifica), un proyecto y una alerta de presupuesto | Responsable |
| 2 | Pegar en Cloud Shell una orden preparada. Activa las API, crea un bucket y una federación de identidades limitada a este repositorio, para que la CI entre sin claves [C10] | Responsable (Claude Code la escribe) |
| 3 | Crear la variante de prueba `lucius-nube`, que nunca se publica como el producto: `sshd`, usuario, inicio automático y KRDP con el usuario del sistema | Claude Code |
| 4 | Workflow manual: construye la imagen y el disco con `--type gce`, lo sube a Cloud Storage (no como artefacto, por el límite de 500 MB), crea la imagen y una VM e2-standard-4 con pantalla virtual y 50 GB de disco. Deja en el resumen `get-screenshot` y `rpm -q krdp` | Claude Code |
| 5 | Instalar Tailscale y Windows App o `mstsc`; poner la contraseña de RDP por SSH, nunca en el chat | Responsable |
| 6 | Parar la VM cuando no se use y borrarla al final | Responsable, o un script de Claude Code |

- **Coste:** 300 USD / 0,134 USD/h ≈ 2240 h, más que las 2160 h de 90 días seguidos, sin contar el disco [C1, C7]. Al acabar, la cuenta de prueba se cierra sola [C1].
- **Minutos de Actions:** cada ejecución del workflow gasta otros ~45 min [P1], o unos 25 desde el 23-12-2026.
- **Otra forma de manejar Google Cloud:** el responsable guarda un token de una hora en el formulario seguro de credenciales y Claude Code usa su `gcloud`. No lo probé.
- **Tailscale es una dependencia de terceros** y necesita tu permiso. Alternativas sin ella:
  - WireGuard: `wireguard-tools` ya viene en la base [U1];
  - RDP limitado a la IP del PC;
  - IAP: sin IP pública, desde el rango 35.235.240.0/20 [C8]. No sirve para el móvil.

### Ruta de respaldo

- **La misma VM, instalada de otra forma:** desde una imagen estándar con `system-reinstall-bootc` (apartado 3a), publicando la variante en ghcr.io, que hoy no cobra [G6]. Publicarla sin firma lo decide el responsable (ADR-002).
- **Otra nube:**
  - Azure: 200 USD en 30 días; una D4s v5 cabe en las ~4 vCPU de la prueba, pero el VHD necesita un agente de aprovisionamiento [A1, A2, A6].
  - AWS: el plan Free con m7i-flex.large, del perfil de 2 núcleos del portátil [W1].

### Riesgos de seguridad

- **Puerto 3389:** KRDP escucha en 0.0.0.0 con un certificado autofirmado [K1]. Nunca debe quedar abierto a Internet: Tailscale o WireGuard, una regla solo para la IP del responsable (/32), o IAP. Hay que comprobar la huella del certificado en la primera conexión.
- **Contraseñas:**
  - ninguna por defecto;
  - el usuario `tester` de la capa de prueba tiene `sudo` sin contraseña y nunca debe llegar a una VM accesible [P1];
  - el inicio automático deja la sesión desbloqueada [K1].
- **CI:**
  - la federación de identidades en lugar de claves JSON [C10];
  - nada de secretos en los registros (el registro ya vuelca la captura en base64 [P1]).
- **Coste:** alerta de presupuesto, parar la VM y vaciar el bucket. Pasar a una cuenta de pago quita la protección de la prueba [C1].

**Siguiente paso:** un plan corto de la fase «Nube» para tu aprobación, con nivel **high** (varios archivos y decisiones). Para revisar la seguridad del acceso, **max**.

## Sin verificar

- **Entorno de ejecución:** si Codespaces tiene KVM; si con la pantalla virtual de GCP basta para que KWin arranque.
- **KRDP en la nube:** su rendimiento con llvmpipe; si `krdp` ya viene en LUCIUS; el archivo del inicio automático en Fedora.
- **Proveedores:** los precios (sacados de calculadoras de terceros); si AWS pide tarjeta y si su plan Free bloquea los tipos no elegibles; Oracle (tarjeta, cobros, recorte de A1, virtualización anidada y precio).
- **Imagen:** que `--type gce` funcione con LUCIUS, y cuánto ocupa y tarda.
- **Fuentes:** todo lo marcado con B.

## Fuentes (todas leídas el 22-12-2026)

| Clave | URL | Tipo |
|---|---|---|
| G1 | https://raw.githubusercontent.com/github/docs/main/data/reusables/actions/supported-github-runners.md | D |
| G2 | https://raw.githubusercontent.com/github/docs/main/content/actions/reference/runners/github-hosted-runners.md | D |
| G3 | https://github.blog/changelog/2024-04-02-github-actions-hardware-accelerated-android-virtualization-now-available/ | B |
| G4 | https://raw.githubusercontent.com/github/docs/main/content/actions/reference/limits.md | D |
| G5 | https://raw.githubusercontent.com/github/docs/main/data/reusables/billing/actions-included-quotas.md · https://raw.githubusercontent.com/github/docs/main/content/billing/concepts/product-billing/github-actions.md | D |
| G6 | https://raw.githubusercontent.com/github/docs/main/content/billing/concepts/product-billing/github-packages.md | D |
| G7 | https://raw.githubusercontent.com/github/docs/main/data/reusables/billing/default-over-quota-behavior.md | D |
| G8 | https://raw.githubusercontent.com/github/docs/main/content/site-policy/github-terms/github-terms-for-additional-products-and-features.md | D |
| G9 | https://raw.githubusercontent.com/github/docs/main/content/billing/concepts/product-billing/github-codespaces.md | D |
| T1 | https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/do-more-with-tunnels/trycloudflare/ | B |
| T2 | https://raw.githubusercontent.com/cloudflare/cloudflared/master/LICENSE | D |
| T3 | https://raw.githubusercontent.com/mxschmitt/action-tmate/master/README.md · …/LICENSE | D |
| T4 | https://raw.githubusercontent.com/owenthereal/action-upterm/main/README.md · https://raw.githubusercontent.com/owenthereal/upterm/master/README.md · …/LICENSE | D |
| T5 | https://tailscale.com/docs/account/manage-plans/free-plans-discounts.md · https://tailscale.com/blog/pricing-v4 · https://tailscale.com/kb/1347/installation (B) · https://raw.githubusercontent.com/tailscale/github-action/main/LICENSE (D) | B/D |
| T6 | https://raw.githubusercontent.com/novnc/noVNC/master/LICENSE.txt | D |
| C1 | https://docs.cloud.google.com/free/docs/free-cloud-features · https://cloud.google.com/signup-faqs | B |
| C2 | https://cloud.google.com/archive/terms/free-trial-20250130 | B |
| C3 | https://cloud.google.com/free/docs/compute-getting-started | B |
| C4 | https://docs.cloud.google.com/compute/docs/instances/nested-virtualization/overview | B |
| C5 | https://docs.cloud.google.com/compute/docs/instances/enable-instance-virtual-display · https://docs.cloud.google.com/compute/docs/instances/capturing-vm-screenshots | B |
| C6 | https://docs.cloud.google.com/compute/docs/images/import-existing-image · https://docs.cloud.google.com/sdk/gcloud/reference/compute/images/import | B |
| C7 | https://calculator.holori.com/gcp/vm/e2-standard-4 · https://gcloud-compute.com/e2-standard-4.html | B |
| C8 | https://docs.cloud.google.com/iap/docs/using-tcp-forwarding | B |
| C9 | https://docs.cloud.google.com/shell/docs/quotas-limits | B |
| C10 | https://github.com/google-github-actions/auth · https://cloud.google.com/blog/products/identity-security/enabling-keyless-authentication-from-github-actions | B |
| A1 | https://azure.microsoft.com/en-us/free/virtual-machines | B |
| A2 | https://learn.microsoft.com/en-us/azure/azure-resource-manager/management/azure-subscription-service-limits · https://learn.microsoft.com/en-us/answers/questions/125954/aks-in-free-account-compute-instance-not-able-to-s | B |
| A3 | https://learn.microsoft.com/azure/virtual-machines/sizes/general-purpose/dsv5-series | B |
| A4 | https://calculator.holori.com/azure/vm/standard-d4s-v5/eastus · https://www.azurespeed.com/AzureVmPricing/Standard_D4s_v5 · https://calculator.holori.com/azure/vm/standard-d4as-v5/eastus | B |
| A5 | https://learn.microsoft.com/azure/virtual-machines/linux/create-upload-generic · https://learn.microsoft.com/cs-cz/azure/virtual-machines/linux/disks-upload-vhd-to-managed-disk-cli | B |
| A6 | https://learn.microsoft.com/en-us/azure/virtual-machines/linux/no-agent | B |
| A7 | https://learn.microsoft.com/azure/bastion/bastion-overview · https://learn.microsoft.com/en-us/azure/bastion/bastion-connect-vm-linux-rdp | B |
| W1 | https://aws.amazon.com/about-aws/whats-new/2025/07/aws-free-tier-credits-month-free-plan · https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-free-tier-usage.html | B |
| W2 | https://aws.amazon.com/free/faqs/ | B |
| W3 | https://aws.amazon.com/about-aws/whats-new/2026/02/amazon-ec2-nested-virtualization-on-virtual · https://aws.amazon.com/about-aws/whats-new/2026/06/nested-virtualization-intel-us-gov-cloud/ | B |
| W4 | https://calculator.holori.com/aws/ec2/m7i-flex.xlarge · https://instances.vantage.sh/aws/ec2/m7i-flex.xlarge | B |
| W5 | https://docs.redhat.com/zh-cn/documentation/red_hat_enterprise_linux/10/html/using_image_mode_for_rhel_to_build_deploy_and_manage_operating_systems/creating-ami-images-by-using-bootc-image-builder-and-uploading-them-to-aws · https://builder.aws.com/content/3L0esRM2Wet3cC1NmR2QUkwOhi2/building-and-deploying-image-mode-systems-on-aws | B |
| O1 | https://docs.oracle.com/en-us/iaas/Content/FreeTier/resourceref.htm · https://infoq.com/news/2026/07/oracle-cloud-free-tier-limits/ | B |
| O2 | https://docs.oracle.com/en-us/iaas/Content/Compute/Tasks/importingcustomimagelinux.htm | B |
| O3 | https://docs.oracle.com/iaas/Content/Compute/References/serialconsole.htm · https://docs.oracle.com/en/learn/oci-inst-vncviewer | B |
| B1 | https://raw.githubusercontent.com/bootc-dev/bootc/main/docs/src/bootc-installation.7.md | D |
| B2 | https://raw.githubusercontent.com/bootc-dev/bootc/main/docs/src/man/bootc-install-to-existing-root.8.md | D |
| B3 | https://raw.githubusercontent.com/bootc-dev/bootc/main/docs/src/man/system-reinstall-bootc.8.md | D |
| B4 | https://docs.fedoraproject.org/ca/bootc/provisioning-gcp/ | B |
| B5 | https://github.com/osbuild/bootc-image-builder (B) · https://raw.githubusercontent.com/osbuild/bootc-image-builder/main/README.md (D) | B/D |
| B6 | https://raw.githubusercontent.com/osbuild/bootc-image-builder-action/main/README.md | D |
| B7 | https://docs.redhat.com/ko/documentation/red_hat_enterprise_linux/10/html/using_image_mode_for_rhel_to_build_deploy_and_manage_operating_systems/creating-gce-images-by-using-bootc-image-builder | B |
| B8 | https://raw.githubusercontent.com/ublue-os/image-template/main/README.md | D |
| B9 | https://docs.fedoraproject.org/es/bootc/provisioning-aws/ | B |
| U1 | https://raw.githubusercontent.com/ublue-os/main/main/packages.json | D |
| K1 | https://raw.githubusercontent.com/KDE/krdp/Plasma/6.8/README.md | D |
| K2 | https://raw.githubusercontent.com/KDE/krdp/master/README.md | D |
| K3 | https://raw.githubusercontent.com/KDE/krdp/master/TESTING.md | D |
| K4 | https://planet.kde.org/arjen-hiemstra-2024-06-25-krdp-in-plasma-6-1 | B |
| K5 | https://packages.fedoraproject.org/pkgs/krdp/krdp · https://pagure.io/fedora-kde/SIG/issue/522 | B |
| K6 | https://bugs.kde.org/show_bug.cgi?id=513368 · https://bugs.kde.org/show_bug.cgi?id=506521 | B |
| K7 | https://discuss.kde.org/t/cant-rdp-when-no-screen-connected/50948 · https://bugs.kde.org/show_bug.cgi?id=481912 | B |
| K8 | https://blogs.kde.org/2025/11/26/going-all-in-on-a-wayland-future/ · https://planet.kde.org/david-edmundson-2026-06-02-ex-11-prepping-for-plasmas-last-x11-supported-release/ | B |
| K9 | https://raw.githubusercontent.com/KDE/krfb/master/README (D) · https://discuss.kde.org/t/krfb-on-wayland-have-to-confirm-remote-control-requested/2650/7 (B) | D/B |
| K10 | https://raw.githubusercontent.com/any1/wayvnc/master/README.md | D |
| K11 | https://wiki.archlinux.org/title/Plasma_Login_Manager · https://fedoraproject.org/wiki/Changes/PlasmaLoginManager | B |
| K12 | https://techcommunity.microsoft.com/blog/windows-itpro-blog/windows-app-now-available-on-all-major-platforms/4246939 · https://www.neowin.net/amp/windows-app-is-now-available-on-android-replaces-remote-desktop/ | B |
| P1 | Este repositorio: [PROGRESO.md](../asistente/PROGRESO.md), [FASE-1-ALBA.md](../fases/FASE-1-ALBA.md), [ESTADO.md](../ESTADO.md), [tests/vm/Containerfile](../../tests/vm/Containerfile), [build.yml](../../.github/workflows/build.yml) y [prepare-runner.sh](../../.github/scripts/prepare-runner.sh) | D |