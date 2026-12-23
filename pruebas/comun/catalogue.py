# SPDX-License-Identifier: GPL-3.0-or-later
"""The ten tests and what each one measures (pruebas/plan.md says how and why)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

MORE, LESS = "mayor", "menor"  # which value is better


@dataclass(frozen=True)
class Metric:
    name: str
    label: str
    unit: str
    better: str
    main: bool = True  # counts in the comparison; the others are only shown
    floor: float = 0.0  # below it, all the values are the same one: they cannot be told apart


@dataclass(frozen=True)
class Test:
    number: int
    key: str
    label: str
    metrics: Tuple[Metric, ...]
    once: bool = False  # it is measured once in each run, not five times


def _group(items: str, unit: str, better: str) -> Tuple[Metric, ...]:
    """Metrics that share unit and direction, written as «name: label; name: label»."""
    pairs = (item.split(":") for item in items.split(";"))
    return tuple(Metric(name.strip(), label.strip(), unit, better) for name, label in pairs)


TESTS: Tuple[Test, ...] = (
    Test(1, "minecraft", "Minecraft", (
        Metric("fps_promedio", "FPS de media", "fps", MORE),
        Metric("fps_1_bajo", "FPS del 1 % más lento", "fps", MORE),
        Metric("fps_01_bajo", "FPS del 0,1 % más lento", "fps", MORE, main=False),
        Metric("tirones", "Tirones de más de 50 ms", "tirones", LESS, main=False),
        Metric("terreno_nuevo", "Trozos de terreno nuevo", "trozos/s", MORE, main=False),
        Metric("ms_tick", "Tiempo de cada paso del mundo", "ms", LESS, main=False),
        Metric("carga", "Carga hasta entrar en el mundo", "s", LESS, main=False),
        Metric("ram_juego", "Memoria del juego", "MiB", LESS, main=False),
    )),
    Test(2, "arranque", "Arranque", (
        Metric("arranque", "Hasta poder abrir una app", "s", LESS),
        Metric("arranque_escritorio", "Hasta el escritorio", "s", LESS, main=False),
    ), once=True),
    Test(3, "reposo", "En reposo", (
        Metric("ram_usada", "Memoria usada", "MiB", LESS),
        # Below half a point it is noise, and a quotient of two noises says nothing.
        Metric("cpu_reposo", "Procesador en uso", "%", LESS, floor=0.5),
        Metric("procesos", "Procesos", "procesos", LESS, main=False),
    ), once=True),
    Test(4, "cpu_memoria", "Procesador y memoria", (
        Metric("mips_1", "7-Zip con un hilo", "MIPS", MORE),
        Metric("mips_todos", "7-Zip con todos los hilos", "MIPS", MORE),
        Metric("memoria_copia", "Copia de memoria", "GB/s", MORE),
        Metric("memoria_triad", "Memoria con cálculo", "GB/s", MORE),
        Metric("memoria_latencia", "Espera de la memoria", "ns", LESS),
    )),
    Test(5, "disco", "Disco (el USB)", (
        *_group("lectura_seguida_1: Lectura seguida, de una en una; lectura_seguida_32: Lectura seguida, de 32 en 32;"
                "escritura_seguida_1: Escritura seguida, de una en una;"
                "escritura_seguida_32: Escritura seguida, de 32 en 32", "MB/s", MORE),
        *_group("lectura_azar_1: Lectura al azar, de una en una; lectura_azar_32: Lectura al azar, de 32 en 32;"
                "escritura_azar_1: Escritura al azar, de una en una;"
                "escritura_azar_32: Escritura al azar, de 32 en 32", "IOPS", MORE),
        Metric("lectura_azar_p99", "Lectura al azar, el 1 % más lento", "µs", LESS, main=False),
        Metric("escritura_azar_p99", "Escritura al azar, el 1 % más lento", "µs", LESS, main=False),
    )),
    Test(6, "archivos", "Archivos pequeños", _group(
        "archivos_crear: Crear; archivos_listar: Listar; archivos_leer: Leer; archivos_renombrar: Renombrar;"
        "archivos_borrar: Borrar", "archivos/s", MORE)),
    Test(7, "nucleo", "Núcleo", _group(
        "llamada: Llamada mínima al sistema; cambio_contexto: Cambio de contexto; crear_hilo: Crear un hilo;"
        "crear_proceso: Crear un proceso; fallo_pagina: Fallo de página; tuberia: Ida y vuelta por una tubería;"
        "tcp_local: Ida y vuelta por TCP local", "µs", LESS)),
    Test(8, "graficos", "Gráficos", (
        Metric("graficos_fps", "Escena 3D, media", "fps", MORE),
        Metric("graficos_1_bajo", "Escena 3D, el 1 % más lento", "fps", MORE),
        Metric("ventana_a_tiempo", "Ventana que se mueve, cuadros a tiempo", "%", MORE, floor=1.0),
        Metric("texto_a_tiempo", "Texto que se desplaza, cuadros a tiempo", "%", MORE, floor=1.0),
        Metric("ventana_fps", "Ventana que se mueve", "fps", MORE, main=False),
        Metric("texto_fps", "Texto que se desplaza", "fps", MORE, main=False),
    )),
    Test(9, "video", "Vídeo", _group(
        "video_leer: Descodificar H.264 en 4K; video_crear: Codificar en 1080p", "fps", MORE)),
    Test(10, "multitarea", "Multitarea", (
        Metric("retraso_p99", "Retraso del 1 % más lento", "µs", LESS),
        Metric("rendimiento_final", "Último minuto frente al primero", "%", MORE),
        Metric("abrir_app", "Abrir una app", "ms", LESS, main=False),
        Metric("retraso_p50", "Retraso de la mitad", "µs", LESS, main=False),
        Metric("retraso_p999", "Retraso del 0,1 % más lento", "µs", LESS, main=False),
        Metric("retraso_maximo", "Retraso máximo", "µs", LESS, main=False),
    ), once=True),
)

BY_NUMBER: Dict[int, Test] = {test.number: test for test in TESTS}

# From the lightest to the heaviest, so the heat of one does not spoil the next. The first two have
# their moment: the start of the system and five minutes after it.
ORDER: Tuple[int, ...] = (2, 3, 7, 6, 4, 5, 9, 8, 1, 10)

FULL, PARTIAL, MISSING = "completo", "parcial", "no_corre"  # how much of a test runs in a system
