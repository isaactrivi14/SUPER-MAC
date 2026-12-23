# SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
# SPDX-License-Identifier: GPL-3.0-or-later
find_package(Qt6 6.8 REQUIRED COMPONENTS Test)

qt_add_executable(tst_cristal tst_cristal.cpp)
target_link_libraries(tst_cristal
    PRIVATE
        Qt6::Test
        cristalstyle
)

# Without a graphics card, both with the glass and without it.
foreach(glass IN ITEMS force 0)
    add_test(NAME tst_cristal_${glass} COMMAND tst_cristal)
    set_tests_properties(tst_cristal_${glass}
        PROPERTIES
            ENVIRONMENT "QT_QPA_PLATFORM=offscreen;QT_QPA_PLATFORMTHEME=none;LUCIUS_CRISTAL=${glass}"
    )
endforeach()
