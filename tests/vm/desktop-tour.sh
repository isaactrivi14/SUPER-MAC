# shellcheck shell=bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# The tour of the desktop that tests/vm/boot-test.sh takes in the first session of a new
# account: what somebody does with the mouse, the keyboard and the command, in order. It is
# apart so that it can also run against another machine. The one who sources it provides:
#
#   desktop STEP [ARGUMENT...]    a step of tests/vm/desktop-checks.sh, in that session
#   keys press|type ...           the keyboard (tests/vm/qmp.py)
#   shoot NAME                    a picture of the screen

desktop_tour() {
    desktop ready
    desktop look dia
    shoot escritorio-dia

    # Super on its own opens the launcher.
    keys press meta_l
    shoot lanzador-dia
    keys press esc

    desktop open arca
    desktop places
    desktop open ajustes
    desktop read ajustes
    shoot ventanas-dia
    desktop about
    shoot acerca-de

    # Uriel's bar: Super + U starts it, over the windows, and it answers to its command.
    desktop shortcut
    keys press meta_l u
    desktop bar idle
    shoot barra-reposo
    desktop set listening 0.7
    shoot barra-escuchando
    desktop set thinking
    shoot barra-pensando
    # While Uriel thinks the shortcut does not take the bar away; Escape stops it.
    keys press meta_l u
    desktop bar thinking
    desktop set idle
    keys press meta_l u
    desktop bar hidden
    desktop close

    desktop night
    desktop look noche
    desktop open terminal arca
    desktop read arca
    shoot ventanas-noche
    keys press meta_l u
    desktop bar idle
    keys type "abre mis proyectos"
    shoot barra-noche
    keys press esc
    desktop bar hidden
    desktop close
    desktop notify
    shoot escritorio-noche
    desktop lock
    shoot bloqueo
    desktop unlock

    desktop session-check
    desktop health
}
