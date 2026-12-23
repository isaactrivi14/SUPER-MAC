# shellcheck shell=bash
# SPDX-License-Identifier: GPL-3.0-or-later
#
# What somebody does with a new computer, in tests/vm/boot-test.sh: they go through KDE's
# first-boot wizard with the mouse and the keyboard, choose the night, make their account,
# and log in with its password. The one who sources it provides vm, vm_within, keys, shoot,
# dark, check, log and elapsed, as boot-test.sh does.

# The button of the corner, «Siguiente» and at the end «Finalizar», on a 1920 x 1080 screen.
next_page() {
    keys click 1276 888
    sleep "${1:-3}"
}

wizard() {
    local first
    check wizard-running vm_within 120 'pgrep -u plasma-setup -x plasma-setup'
    shoot asistente-bienvenida 12
    keys press ret  # the first page has only a button
    sleep 3
    next_page  # the language
    next_page  # the keyboard
    shoot asistente-dia
    keys click 1110 500  # our page: the card of the night
    shoot asistente-noche 6
    check wizard-night vm 'grep -x LookAndFeelPackage=org.lucius.aurea.noche /run/plasma-setup/.config/kdeglobals'
    next_page

    # The account, with the keyboard in the first box. The second one fills itself in. From one
    # password to the other there are two Tab keys: the first one stops at the button of the
    # eye, and what is typed there goes to the box it is in.
    first=${name:0:1}
    keys press shift "${first,,}"
    keys type "${name:1}"
    keys press tab
    keys press tab
    keys type "$password"
    keys press tab
    keys press tab
    keys type "$password"
    shoot asistente-cuenta 2
    next_page
    shoot asistente-equipo 1  # the name of the computer
    next_page
    shoot asistente-hora 1
    next_page
    shoot asistente-final 1
    next_page 1
    check wizard-done vm_within 60 'test -e /etc/plasma-setup-done'
    check account-made vm "id -nG $account | grep -w wheel"
}

login() {
    local start
    check login-screen vm_within 60 'pgrep -f "[p]lasma-login-greeter"'
    shoot inicio-de-sesion 20
    dark login-night
    # With a key, the clock leaves its place to the account and its password.
    keys press shift
    shoot inicio-de-sesion-cuenta
    dark login-box 920 607 110 17  # the box of the password, beside its text
    keys type "$password"
    keys press ret
    start=$(date +%s)
    check login-with-password vm_within 120 "pgrep -u $account -x plasmashell"
    login_seconds=$(elapsed "$start")
}

# first_boot ACCOUNT NAME PASSWORD: the wizard gets ACCOUNT out of NAME, that starts in upper
# case. The keyboard of the VM has only letters and digits. It ends well if ACCOUNT gets in.
first_boot() {
    local account=$1 name=$2 password=$3 login_seconds
    wizard
    # The rest of the test needs the account, whatever happens to the wizard.
    if ! vm "id $account" > /dev/null 2>&1; then
        log "AVISO: el asistente no ha creado la cuenta: la crea la prueba"
        vm "useradd --create-home --groups wheel $account; echo '$account:$password' | chpasswd
            touch /etc/plasma-setup-done
            rm -f /etc/plasmalogin.conf.d/99-plasma-setup.conf
            systemctl reset-failed display-manager.service; systemctl restart display-manager.service" || true
    fi
    login
    if vm "pgrep -u $account -x plasmashell" > /dev/null 2>&1; then
        log "Sesión nueva: plasmashell en marcha a los $login_seconds s de escribir la contraseña"
    else
        log "AVISO: no se ha podido entrar con la contraseña: entra solo"
        vm "mkdir -p /etc/plasmalogin.conf.d
            printf '[Autologin]\nUser=$account\nSession=plasma\n' > /etc/plasmalogin.conf.d/50-boot-test.conf
            systemctl reset-failed display-manager.service; systemctl restart display-manager.service" || true
        vm_within 180 "pgrep -u $account -x plasmashell"
    fi
}
