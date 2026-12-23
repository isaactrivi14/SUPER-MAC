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
#   dark NAME                     a check: what is on the screen is the night

# click_on ROLE NAME [SCALE]: Uriel says where something is, and the mouse goes there.
click_on() {
    local said
    said=$(desktop where "$@")
    echo "$said"
    # shellcheck disable=SC2046  # two numbers
    keys click $(sed -n 's/^WHERE //p' <<< "$said")
}

desktop_tour() {
    # The night of the first-boot wizard has come to the account, and now it changes to the day.
    desktop ready
    desktop look noche
    shoot primer-escritorio
    desktop change dia
    desktop look dia
    shoot escritorio-dia

    # The corner of the screen is the clock, and a click on the clock is the calendar.
    keys click 1919 1
    shoot calendario-dia
    keys press esc

    # Super on its own opens the launcher.
    keys press meta_l
    shoot lanzador-dia
    keys press esc

    desktop open arca
    desktop places
    click_on list_item Descargas
    desktop opened Descargas
    click_on push_button Atrás
    desktop opened Proyectos
    desktop open ajustes
    desktop read ajustes
    shoot ventanas-dia
    desktop about
    shoot acerca-de

    # Uriel's bar: Super + U starts it, over the windows, and it answers to its command.
    desktop shortcut
    keys press meta_l u
    desktop bar idle
    desktop in-front ajustes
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

    # The lock screen has the night, also when the desktop is in its day.
    desktop lock
    shoot bloqueo
    dark lock-night
    keys press shift
    shoot bloqueo-cuenta
    desktop unlock

    desktop change noche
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

    # A screen at 150 %, as many laptops have.
    desktop scale 1.5
    desktop open arca-150
    click_on list_item Imágenes 1.5
    desktop opened Imágenes
    click_on push_button Atrás 1.5
    desktop opened Proyectos
    shoot escala-150
    desktop close
    desktop scale 1

    desktop session-check
    desktop health
}
