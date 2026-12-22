# SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
# SPDX-License-Identifier: GPL-3.0-or-later
find_package(Qt6 6.8 REQUIRED COMPONENTS QuickTest)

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

add_test(NAME tst_urielbar COMMAND tst_urielbar)
# The machine's own settings must not decide the results.
set_tests_properties(tst_urielbar
    PROPERTIES
        ENVIRONMENT "XDG_CONFIG_HOME=${CMAKE_CURRENT_BINARY_DIR}/config;XDG_CONFIG_DIRS=${CMAKE_CURRENT_BINARY_DIR}/config"
)
