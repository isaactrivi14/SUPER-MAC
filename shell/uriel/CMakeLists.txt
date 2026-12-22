# SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
# SPDX-License-Identifier: GPL-3.0-or-later
cmake_minimum_required(VERSION 3.22)
project(uriel-bar VERSION 0.1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(Qt6 6.8 REQUIRED COMPONENTS Core DBus Gui Qml Quick QuickTemplates2 ShaderTools)
find_package(KF6Config 6.0 REQUIRED)
find_package(KF6WindowSystem 6.0 REQUIRED)
find_package(LayerShellQt 6.0 REQUIRED)
qt_standard_project_setup(REQUIRES 6.8)

add_compile_definitions(QT_NO_CAST_FROM_ASCII QT_NO_CAST_TO_ASCII)

# The bar without its window, so that the tests can load it on its own.
qt_add_library(urielbar STATIC)
qt_add_qml_module(urielbar
    URI Lucius.UrielBar
    OUTPUT_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/Lucius/UrielBar"
    QML_FILES
        qml/Aura.qml
        qml/AuraMotion.qml
        qml/Bar.qml
        qml/BarButton.qml
        qml/BarField.qml
        qml/Demo.qml
        qml/Glyph.qml
        qml/Hint.qml
    SOURCES
        src/barcontroller.cpp
        src/barcontroller.h
        src/motionpreference.cpp
        src/motionpreference.h
)
qt_add_shaders(urielbar "urielbar_shaders"
    PREFIX "/qt/qml/Lucius/UrielBar"
    NOHLSL
    NOMSL
    FILES
        shaders/aura.frag
)
target_include_directories(urielbar PUBLIC src)
target_link_libraries(urielbar
    PUBLIC
        Qt6::Quick
    PRIVATE
        KF6::ConfigCore
        Qt6::DBus
)

qt_add_library(urielbarwindow STATIC
    src/barwindow.cpp
    src/barwindow.h
)
target_link_libraries(urielbarwindow
    PUBLIC
        Qt6::Quick
        urielbar
    PRIVATE
        KF6::WindowSystem
        LayerShellQt::Interface
)

qt_add_executable(uriel-bar
    src/barservice.cpp
    src/barservice.h
    src/main.cpp
)
target_compile_definitions(uriel-bar PRIVATE URIELBAR_VERSION="${PROJECT_VERSION}")
target_link_libraries(uriel-bar
    PRIVATE
        Qt6::DBus
        Qt6::Quick
        urielbarplugin
        urielbarwindow
)

install(TARGETS uriel-bar RUNTIME DESTINATION "${CMAKE_INSTALL_BINDIR}")
configure_file(data/io.github.isaactrivi14.UrielBar1.desktop.in io.github.isaactrivi14.UrielBar1.desktop @ONLY)
configure_file(data/io.github.isaactrivi14.UrielBar1.service.in io.github.isaactrivi14.UrielBar1.service @ONLY)
# KDE reads the shortcut from kglobalaccel/ and D-Bus starts the bar the first time.
install(
    FILES "${CMAKE_CURRENT_BINARY_DIR}/io.github.isaactrivi14.UrielBar1.desktop"
    DESTINATION "${CMAKE_INSTALL_DATADIR}/kglobalaccel"
)
install(
    FILES "${CMAKE_CURRENT_BINARY_DIR}/io.github.isaactrivi14.UrielBar1.service"
    DESTINATION "${CMAKE_INSTALL_DATADIR}/dbus-1/services"
)

include(CTest)
if(BUILD_TESTING)
    add_subdirectory(tests)
endif()
