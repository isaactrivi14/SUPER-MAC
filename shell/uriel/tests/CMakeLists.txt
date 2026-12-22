# SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
# SPDX-License-Identifier: GPL-3.0-or-later
find_package(Qt6 6.8 REQUIRED COMPONENTS QuickTest Test)

qt_add_executable(tst_urielbar tst_urielbar.cpp)
target_compile_definitions(tst_urielbar
    PRIVATE
        QUICK_TEST_SOURCE_DIR="${CMAKE_CURRENT_SOURCE_DIR}"
)
target_link_libraries(tst_urielbar
    PRIVATE
        Qt6::QuickTest
        urielbar
        urielbarplugin
)

qt_add_executable(tst_barwindow tst_barwindow.cpp)
target_link_libraries(tst_barwindow
    PRIVATE
        Qt6::Test
        urielbarplugin
        urielbarwindow
)

add_test(NAME tst_urielbar COMMAND tst_urielbar)
add_test(NAME tst_barwindow COMMAND tst_barwindow)
# The machine's own settings must not decide the results.
set_tests_properties(tst_urielbar tst_barwindow
    PROPERTIES
        ENVIRONMENT "XDG_CONFIG_HOME=${CMAKE_CURRENT_BINARY_DIR}/config;XDG_CONFIG_DIRS=${CMAKE_CURRENT_BINARY_DIR}/config"
)
