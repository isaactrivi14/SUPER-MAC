# Primera experiencia de LUCIUS: especificación ejecutable

> Estado: especificación aprobada por Isaac el 30-12-2026, pendiente de
> implementación. Este documento no afirma que el instalador exista.
> Última revisión: 30-12-2026.

## 1. Recorrido aprobado

1. El equipo arranca desde USB al Cielo de Áurea con «Bienvenido a LUCIUS».
2. Dos acciones en lenguaje llano: **Probar sin instalar** e **Instalar**.
3. Si la persona no toca nada durante el tiempo de espera definido en
   PE-03, LUCIUS entra automáticamente a probar, sin tocar el disco.
4. Instalar hace como máximo tres preguntas: idioma, dónde instalarlo y
   nombre de la persona. Todo lo demás se detecta o usa un valor seguro.
5. Mientras instala se ve el escritorio real en vivo, no una pantalla
   muerta: la persona puede explorar sin escribir en el disco destino.
6. Al reiniciar, Uriel saluda por el nombre elegido y ofrece traer
   archivos y fotos del sistema anterior. Nada se copia sin confirmación
   física de Custodio.

Modo automático: quien ya sabe puede instalar sin preguntas con un
archivo de respuestas previo y verificado. Sin ese archivo, el modo
automático no adivina discos ni borra nada.

## 2. Qué es maqueta y qué es software hoy

| Pieza | Estado real | Evidencia |
|---|---|---|
| Cielo de Áurea y pantallas de bienvenida | Maqueta Áurea v1 · propuesta | `design/aurea/v1/`, `design/aurea/preview.html` |
| Tokens y contraste | Software de verificación | `design/aurea/tokens/`, `contrast.json`, CI |
| Arranque de imagen en VM | Software probado en CI | `tests/vm/`, boot test en verde |
| Workspace Blood 0.0.28 | Software en `main` | `blood/`, PR #27 |
| Instalador guiado/automático | No existe todavía | Esta especificación |
| USB en vivo con Probar/Instalar | No existe todavía | Esta especificación |
| Saludo de Uriel tras reiniciar | No existe todavía | Uriel existe; el saludo no |
| Imagen firmada publicable | Aparcada por decisión de Isaac | Issue #17 |

Regla de honestidad: ninguna captura de maqueta se presenta como
software, y ningún criterio de esta especificación se marca cumplido
sin la evidencia que su fila exige.

## 3. Estados

La primera experiencia es una máquina de estados única, idéntica en
Blood y en Rust, alimentada por los mismos fixtures.

| Estado | Entrada | Salidas |
|---|---|---|
| `arranque_usb` | Firmware entrega control al medio en vivo | `bienvenida`, `error_medio` |
| `bienvenida` | Cielo de Áurea visible, foco en Probar | `probando`, `pregunta_idioma`, `probando` por espera |
| `probando` | Sesión en vivo sin escritura en disco destino | `pregunta_idioma` (Instalar desde escritorio), `apagado` |
| `pregunta_idioma` | Elección de idioma | `pregunta_destino`, `bienvenida` (atrás) |
| `pregunta_destino` | Destinos seguros detectados | `pregunta_nombre`, `error_sin_destino` |
| `pregunta_nombre` | Nombre para el saludo y la cuenta | `confirmacion_custodio` |
| `confirmacion_custodio` | Resumen en lenguaje llano de qué se tocará | `instalando`, `pregunta_destino` (cancelar) |
| `instalando` | Escritorio en vivo visible, progreso honesto | `listo_reiniciar`, `error_instalacion` |
| `listo_reiniciar` | Instalación verificada | `primer_arranque` |
| `primer_arranque` | Sistema instalado arranca | `saludo_uriel`, `error_primer_arranque` |
| `saludo_uriel` | Saludo por nombre, oferta de migración | `escritorio`, `migracion` |
| `migracion` | Copia confirmada por Custodio | `escritorio`, `error_migracion` |
| `error_*` | Fallo con código y causa | Vuelta atrás según §6 |

Invariantes:

- Ningún estado anterior a `confirmacion_custodio` escribe en el disco
  destino. Probar nunca escribe en el disco destino.
- Cancelar en `confirmacion_custodio` deja el equipo exactamente como
  estaba; el foco inicial es Cancelar.
- `instalando` nunca bloquea el escritorio en vivo ni oculta el
  progreso: etapa actual, porcentaje solo si es medible y tiempo
  restante solo como estimación etiquetada.
- Todo error muestra código, causa en lenguaje llano y siguiente paso;
  el detalle técnico va al registro, no a la cara de la persona.

## 4. Criterios de aceptación medibles

Presupuestos a validar en hardware real (§7); no son resultados.

| ID | Criterio | Medida | Evidencia exigida |
|---|---|---|---|
| PE-01 | De encender a bienvenida usable | ≤ 60 s desde USB 3.0 en el Celeron N4500 | Vídeo o registro con marcas de tiempo, 3 arranques |
| PE-02 | Bienvenida accesible | Foco visible, teclado completo, contraste AA en peor fondo, reducir movimiento respetado | Puerta de contraste + recorrido de teclado grabado |
| PE-03 | Entrada automática a probar | Sin interacción durante 30 s entra a `probando`; cualquier tecla o clic cancela la cuenta | Prueba de estados con reloj simulado, Blood y Rust |
| PE-04 | Probar no toca el disco | Cero escrituras en disco destino durante 30 min de sesión en vivo | Comparación de hashes/sectores antes y después en VM y en hardware |
| PE-05 | Máximo tres preguntas | Idioma, destino y nombre; ninguna otra pregunta bloqueante | Recorrido grabado + fixture de estados |
| PE-06 | Destino seguro por defecto | Nunca preselecciona un disco con sistema o datos sin decirlo en lenguaje llano; disco del medio en vivo excluido | Fixtures adversos: disco único, doble arranque, disco lleno, medio en vivo |
| PE-07 | Confirmación Custodio | Resumen exacto de particiones afectadas; foco en Cancelar; sin confirmación física no hay escritura | Prueba de estados + revisión de seguridad |
| PE-08 | Escritorio visible instalando | Escritorio en vivo responde durante toda la instalación; sin pantalla congelada > 2 s | Registro de frames y latencia de entrada en el N4500 |
| PE-09 | Progreso honesto | Porcentaje monótono y ligado a bytes/etapas reales; nunca 100 % antes de verificar | Registro de instalación comparado con etapas |
| PE-10 | Instalación verificada | Al terminar: arranque del sistema instalado y sesión gráfica comprobados antes de `listo_reiniciar` | Boot test del destino, no solo del medio |
| PE-11 | Saludo de Uriel | Saluda con el nombre elegido en ≤ 10 s tras sesión gráfica; oferta de migración sin copiar nada | Grabación de primer arranque |
| PE-12 | Migración con permiso | Copia solo lo confirmado; origen intacto; reanudable si se interrumpe | Fixture con archivos y fotos, interrupción forzada |
| PE-13 | Modo automático | Con archivo de respuestas válido: cero preguntas; sin archivo o con disco ambiguo: se detiene sin escribir | Fixtures de respuestas válidas e inválidas |
| PE-14 | Rendimiento Áurea | Bienvenida y escritorio a 60 fps a 1920×1080 en Intel UHD del N4500, o degradación declarada y medida, nunca silenciosa | Medición en hardware real (§7) |
| PE-15 | Vuelta atrás | Todo fallo de §6 deja el sistema anterior arrancable o el medio en vivo funcional | Matriz de fallos inyectados en VM |

## 5. Errores

| Código | Situación | Mensaje en lenguaje llano | Acción |
|---|---|---|---|
| `PE-E01` | Medio USB ilegible o incompleto | «Este USB no se pudo leer completo» | No arranca instalación; sugiere regrabar el USB |
| `PE-E02` | Sin destino seguro | «No encontré un lugar seguro donde instalar» | Vuelve a `probando`; no ofrece borrar por defecto |
| `PE-E03` | Espacio insuficiente | «No hay espacio suficiente en el lugar elegido» | Muestra cuánto falta; permite otro destino |
| `PE-E04` | Destino con datos no confirmado | «Ahí ya hay un sistema o archivos» | Exige confirmación Custodio reforzada o cancela |
| `PE-E05` | Fallo de escritura | «Algo falló al escribir; tu sistema anterior sigue intacto» | Vuelta atrás §6 y registro exportable |
| `PE-E06` | Fallo de arranque instalado | «LUCIUS no arrancó tras instalar» | Ofrece arrancar el sistema anterior y reparar |
| `PE-E07` | Migración interrumpida | «La copia se detuvo; nada se borró del origen» | Reanudar o descartar copia parcial |
| `PE-E08` | Archivo automático inválido | «El archivo de instalación automática no es válido» | Se detiene sin escribir; detalla el campo |

## 6. Vuelta atrás

- Antes de `confirmacion_custodio`: no hay nada que deshacer.
- Durante `instalando`: la escritura va a particiones nuevas o a un
  destino confirmado; el cargador de arranque anterior no se sustituye
  hasta que la instalación verifica (PE-10). Si algo falla, se retiran
  solo las particiones creadas por LUCIUS y se restaura el arranque
  anterior.
- Tras `listo_reiniciar`: el sistema anterior sigue seleccionable en el
  menú de arranque durante el periodo de gracia definido en el ADR de
  instalación; borrarlo exige acción explícita posterior, nunca ocurre
  en la primera experiencia.
- Migración: el origen nunca se modifica; la copia parcial vive en una
  carpeta marcada y se puede descartar sin tocar el origen.
- Todo fallo deja un registro exportable en el medio en vivo para
  soporte, sin datos personales ni secretos.

## 7. Qué falta medir en el Celeron N4500

Hardware de referencia de Isaac: HP Laptop 14-dq3xxx, Intel Celeron
N4500 (2 núcleos, sin AVX2), 8 GB de RAM, Intel UHD integrada.
Faltan Secure Boot y tipo exacto de disco.

Mediciones pendientes, ninguna sustituible por VM:

1. PE-01: tiempo real de USB a bienvenida, 3 arranques en frío.
2. PE-08 y PE-14: frames y latencia de entrada de bienvenida y
   escritorio a 1920×1080, con binarios Blood `BLOOD_CPU=generic`.
3. Memoria residente de sesión en vivo + instalador en paralelo.
4. Tiempo de instalación completo y de primer arranque.
5. Comportamiento con Secure Boot activado y desactivado.
6. Suspensión, Wi-Fi, audio y brillo en la sesión en vivo.

La puerta de evidencia QA no cierra ninguna fila PE solo con VM.

## 8. Doble vía Blood y Rust

Misma especificación, mismos fixtures, resultados comparables.

| Pieza | Blood | Rust | Motivo |
|---|---|---|---|
| Máquina de estados y preguntas | Sí | Sí | Núcleo comparable de la doble vía |
| Interfaz de bienvenida Áurea | Sí, `pkg/ui` | Sí | Medir fps y memoria en el N4500 en ambas |
| Detección de discos y particionado | No | Sí | Ruta de confianza; Blood pre-alfa |
| Escritura de imagen y cargador | No | Sí | Ruta de confianza y firma |
| Confirmación Custodio | Cliente | Servicio | Custodio manda; la UI solo pide |
| Saludo y migración de Uriel | Cliente | Servicio | Uriel y Custodio ya viven en Rust |

Fixtures compartidos: cada transición de §3 y cada error de §5 como
caso ejecutable en ambas vías, con reloj y discos simulados. La
paridad se demuestra con la matriz requisito→caso, no con conteos de
pruebas sueltos.

## 9. Decisiones abiertas

- Cielo de Áurea en movimiento lento frente a quieto y minimalista en
  la bienvenida: sin cerrar; se decide con PE-14 medido.
- Periodo de gracia del sistema anterior en el menú de arranque.
- Cifrado de disco en la primera experiencia: fuera de las tres
  preguntas; requiere decisión de Isaac antes de diseñar el flujo.
- Idiomas de lanzamiento y teclado por defecto según idioma elegido.
