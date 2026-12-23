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
#   dark NAME [X Y WIDTH HEIGHT]  a check: the screen, or that part of it, is the night
#   glass NAME X Y WIDTH HEIGHT   a check: that part of the screen is glass, with its blur
#   page NAME dia|noche X Y WIDTH HEIGHT
#                                 a check: that part has the colour of the documents of that theme

# click_on ROLE NAME [SCALE]: Uriel says where something is, and the mouse goes there.
click_on() {
    local said
    said=$(desktop where "$@")
    echo "$said"
    # shellcheck disable=SC2046  # two numbers
    keys click $(sed -n 's/^WHERE //p' <<< "$said")
}

desktop_tour() {
    # The night of the first-boot wizard has come to the account. The dock is glass up to its
    # corners, that KSvg forgets in the first theme of a session (tools/aurea_build.py).
    desktop ready
    desktop look noche
    shoot primer-escritorio
    glass glass-dock-night 1131 1010 9 48

    # The menus are glass from the first one, and so are the bars of the file manager: both are
    # looked at where they have no text, over the ring of the sky.
    keys click 1452 300 right
    shoot menu-noche
    glass glass-menu 1602 312 140 84
    keys press esc
    desktop open arca-aro
    shoot arca-noche
    glass glass-sidebar-night 630 680 110 190

    # It changes to the day with that window open.
    desktop change dia
    desktop look dia
    shoot arca-dia
    glass glass-sidebar-day 630 680 110 190
    # The terminal of the file manager is glass too, under its files.
    keys press f4
    shoot arca-terminal
    glass glass-panel-day 640 780 960 90
    keys press f4
    keys press alt f3
    shoot menu-ventana
    keys press esc
    desktop close dolphin
    shoot escritorio-dia
    glass glass-dock-day 1131 1010 9 48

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

    # The terminal is dark glass, also by day: here, over a window and over the sky. The parts
    # of it that are looked at have no text.
    desktop open terminal
    keys type "ls"
    keys press ret
    shoot cristal-dia
    glass glass-terminal-day 640 760 860 150
    glass glass-title-day 1180 438 300 20
    desktop close konsole
    desktop maximize arca
    shoot ventana-maximizada
    desktop close dolphin

    # The code of the editor has the colours of the theme, and a dialog, one main button.
    desktop open codigo
    shoot codigo-dia
    keys press ctrl o
    shoot abrir-dia
    keys press esc
    desktop close kwrite

    desktop open arca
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
    dark lock-box 920 620 110 17  # the box of the password, beside its text
    desktop unlock

    desktop change noche
    desktop look noche
    desktop open terminal arca
    desktop read arca
    shoot ventanas-noche
    keys click 1400 600
    desktop in-front terminal
    keys type "ls"
    keys press ret
    shoot cristal-noche
    glass glass-terminal-night 640 760 860 150
    glass glass-title-night 1180 438 300 20
    keys press ctrl shift t
    shoot pestanas-noche
    glass glass-tabs-night 1210 518 270 18
    keys press meta_l u
    desktop bar idle
    keys type "abre mis proyectos"
    shoot barra-noche
    keys press esc
    desktop bar hidden
    desktop close
    desktop notify
    shoot escritorio-noche
    desktop open codigo
    shoot codigo-noche
    page page-night noche 1000 800 480 80
    desktop close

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

    # The other two skies of the image, sunset and noon.
    desktop wallpaper LuciusTarde
    shoot escritorio-ocaso
    desktop change dia
    shoot escritorio-mediodia

    desktop session-check
    desktop health
}
