# Lo que necesito de ti

> Una sola lista para las pruebas de rendimiento: qué conectar, qué ventanas aceptar, qué claves tener a mano y qué puede salir mal. Cuando lo tengas todo, sigue los pasos del final.

## Ten a mano

| Qué | Para qué |
|---|---|
| Un SSD USB de 32 GB o más, sin nada que quieras guardar | **Se borra entero.** Un pendrive también vale, pero entonces las pruebas 5 y 6 miden el pendrive, y todo LUCIUS va más despacio |
| Un puerto USB 3 del portátil, sin adaptador ni ladrón | Los suelen marcar en azul o con «SS» |
| El cargador, puesto todo el rato | Sin él, los dos sistemas van más lentos |
| Internet solo al principio, y tu cuenta de GitHub abierta en el navegador del portátil | Unos 4 GB de LUCIUS, que están en tu repositorio privado, y 0,6 GB de Minecraft |
| 5 GB libres en Windows | Para lo descargado. Después lo puedes borrar |
| Tu contraseña o tu PIN de Windows | Entras tú dos veces |
| La clave de recuperación de BitLocker, en el celular o en papel | Solo por si Windows la pide. Está en aka.ms/myrecoverykey. No me la mandes |
| Minecraft: Java Edition, comprado | Si no lo tienes, di que no: las otras nueve pruebas siguen |

## Lo que vas a aceptar

| Dónde | Qué sale | Qué haces |
|---|---|---|
| Al abrir `PREPARAR-USB.cmd` | Windows avisa de que no conoce al editor | «Más información» y «Ejecutar de todas formas» |
| Justo después | Permiso de administrador, para grabar el USB | Sí |
| En esa ventana | El nombre, el tamaño y el identificador del USB | Compruébalo. Si es ese, escribe `BORRAR` |
| Al abrir `EMPEZAR.cmd` | Si descarga Minecraft y si empieza | `s` |
| Justo después | Permiso de administrador, una sola vez en toda la corrida | Sí |

## Qué puede salir mal

| Si pasa esto | Qué es | Qué haces |
|---|---|---|
| Al reiniciar sale un menú azul | El portátil no deja elegir el USB desde Windows | «Usar un dispositivo» y el USB |
| LUCIUS no arranca y vuelve Windows | Suele ser el arranque seguro: algunos portátiles solo aceptan Windows | Nada: se para solo y te dice qué mandarme. A veces basta con permitir en la BIOS «MS UEFI CA» o «3rd Party CA» |
| Decides apagar el arranque seguro en la BIOS | Es decisión tuya, y lo haces tú | Antes, ten la clave de BitLocker: Windows puede pedirla. Al terminar te recuerdo que lo vuelvas a encender |
| Windows pide la clave de BitLocker | Ha notado el cambio de arranque | La escribes. No se pierde nada |
| La pantalla lleva más de diez minutos congelada | LUCIUS se ha colgado, y no ha podido reiniciar solo | Mantén el botón de encendido diez segundos y vuelve a encender: entra Windows y las pruebas siguen |
| El portátil quema o hace mucho ruido | Está a tope a propósito | Ponlo en una mesa, con aire debajo. LUCIUS para la prueba a los 95 °C |

LUCIUS no escribe en ningún disco del portátil: al arrancar los deja en solo lectura, y si no puede, no empieza. Lo que cambia en Windows (el plan de energía y unas tareas programadas) vuelve a como estaba al terminar, y también si lo dejas a medias con `EMPEZAR.cmd -Quitar`.

## Los pasos

1. En el portátil, descarga en la misma carpeta todos los archivos de esta versión.
2. Haz clic derecho en `LUCIUS-USB.zip` y elige «Extraer todo». En la carpeta que sale, abre `PREPARAR-USB.cmd`. Tarda entre cinco y veinte minutos, según el USB.
3. Guarda tu trabajo y cierra tus programas. En la unidad PRUEBAS, abre `EMPEZAR.cmd`.
4. El portátil reinicia, prueba LUCIUS un par de minutos y vuelve a Windows. **Entra con tu contraseña.** Si todo fue bien, reinicia otra vez y empieza lo largo.
5. Déjalo de dos a tres horas con la tapa abierta, sin tocarlo y sin desconectar nada. Cuando vuelva Windows, **entra otra vez** y déjalo otro tanto.
6. Se abre el informe. Mándame por el chat el archivo `.zip` que está en `resultados`, y escribo la interpretación.

El tiempo es un cálculo mío, sumando lo que dura cada prueba: en un portátil no se ha hecho todavía.
