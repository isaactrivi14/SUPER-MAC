# Pruebas de rendimiento: diagnóstico

> LUCIUS frente a Windows, en el mismo portátil y con las mismas diez pruebas. Lo pide [PROMPT_PRUEBAS_RENDIMIENTO.md](../PROMPT_PRUEBAS_RENDIMIENTO.md). Escrito el 23-12-2026, antes de medir nada, y completado ese día con lo que dijeron los ensayos.

## ¿Dónde corre Claude?

En la nube, sin acceso al portátil. Por eso entrego una imagen para grabar en el USB, y los pasos para hacerlo. Tú abres `EMPEZAR.cmd` desde el USB, y al terminar me mandas la carpeta de resultados. Todo se ensaya antes en GitHub Actions: Windows, en una de sus máquinas; LUCIUS, en QEMU con KVM.

## ¿Cómo corre LUCIUS en este portátil?

**Ha arrancado en máquinas virtuales con UEFI, también desde un USB y con el arranque seguro, y nunca en este equipo.** Es Fedora con su núcleo y sus controladores, así que lo normal es que arranque, pero hay que verlo. La primera vez hay un ensayo de dos minutos: arranca, escribe un archivo en el USB y vuelve a Windows. Si sale bien, sigue solo con la corrida completa. Si no, se para y guarda el registro; entonces preparo el camino de la máquina virtual (QEMU con WHPX, comparado con un Alpine en la misma máquina, nunca con Windows).

Ningún disco del portátil se puede escribir desde LUCIUS: al arrancar, el núcleo deja en solo lectura todos los que no son el USB, que se reconoce por el identificador de su tabla de particiones.

## ¿Qué puede correr hoy?

| # | Prueba | Nivel | Qué falta o qué hay que saber |
|---|---|---|---|
| 1 | Minecraft | completo | Java 25 va en el USB. El juego se descarga de Mojang en el portátil, porque no se puede repartir. En la máquina virtual, sin tarjeta gráfica, es nivel B: ahí lo dibuja el procesador, con OpenGL, porque el juego se salta el Vulkan por programa |
| 2 | Arranque | completo | El tiempo de GRUB solo se conoce si el firmware lo apunta (tabla FPDT); si no, se dice |
| 3 | Reposo | completo | |
| 4 | Procesador y memoria | completo | |
| 5 | Disco | completo | En la partición exFAT del USB, la misma para los dos |
| 6 | Archivos pequeños | completo | Btrfs en LUCIUS y NTFS en Windows, los dos en el USB |
| 7 | Núcleo | completo | |
| 8 | Gráficos y ventanas | completo | |
| 9 | Vídeo | completo | |
| 10 | Multitarea y resistencia | completo | LUCIUS lee la temperatura del procesador y para a los 95 °C |

«Completo» dice que LUCIUS tiene lo que la prueba necesita. Lo que ya se ha visto funcionar está en [README.md](README.md#qué-está-comprobado).

## Decisiones

- **Mismo programa en los dos.** Los propios, 7-Zip, fio, FFmpeg y x264 salen del mismo código, con el mismo Clang y las mismas opciones, en una sola orden (`programas/construir.sh`).
- **Un solo corredor**, en Python, para los dos sistemas. Lo único distinto es cómo se arranca, cómo se cambia de sistema y cómo se restaura.
- **La imagen de LUCIUS no se toca.** El modo de pruebas vive solo en el disco del USB: una cuenta que entra sola y un vigilante.
- **Qué deja LUCIUS en el portátil: nada en sus discos.** Tampoco cambia el reloj del equipo, que Windows guarda en hora local, ni el orden de los arranques. En la memoria del firmware, su cargador (shim) apunta `SbatLevel`, la lista de cargadores que ya no son seguros; solo la lee él, y Windows también la escribe en sus actualizaciones.
- **Arranque seguro.** El cargador lleva las dos firmas de Microsoft, la de 2011 y la de 2023, así que vale para equipos con cualquiera de las dos. Algunos portátiles traen apagada la opción que las acepta («Microsoft 3rd Party UEFI CA» o parecida); en ese caso LUCIUS no arranca, vuelve Windows y el recorrido lo dice.
- **Los pasos del mundo de Minecraft** se dan dos veces, con el jugador en modo creativo, y solo cuenta la segunda: en la primera, Java aún está compilando el juego.
- **Variación:** la distancia entre los cuartiles de las repeticiones, dividida entre la mediana. El mínimo y el máximo se dan siempre.
- **Lo que no será igual:** Windows arranca de su disco interno y LUCIUS del USB. El portátil tiene 8 GB de memoria, y Minecraft pide 4 GB para Java en los dos.
