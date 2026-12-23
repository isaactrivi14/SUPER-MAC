# SPDX-FileCopyrightText: 2026 Los autores de LUCIUS
# SPDX-License-Identifier: GPL-3.0-or-later
cmake_minimum_required(VERSION 3.22)
project(cristal VERSION 0.1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(Qt6 6.8 REQUIRED COMPONENTS Widgets)
find_package(KF6WindowSystem 6.0 REQUIRED)
qt_standard_project_setup(REQUIRES 6.8)

add_compile_definitions(QT_NO_CAST_FROM_ASCII QT_NO_CAST_TO_ASCII)
# Every program of the desktop loads the plugin: none of its names can meet theirs.
set(CMAKE_CXX_VISIBILITY_PRESET hidden)
set(CMAKE_VISIBILITY_INLINES_HIDDEN ON)

set(CRISTAL_UNION "${CMAKE_INSTALL_FULL_LIBDIR}/lucius/UnionWidgetsStyle.so"
    CACHE FILEPATH "Where the image keeps the style of KDE that this one stands in for")

# The style without the plugin, so that the tests can use it with any other one below.
qt_add_library(cristalstyle STATIC
    src/cristalstyle.cpp
    src/cristalstyle.h
    src/glass.cpp
    src/glass.h
    src/material.h
    src/popupglass.cpp
    src/popupglass.h
    src/shadow.cpp
    src/shadow.h
    src/touches.cpp
    src/touches.h
    src/windowglass.cpp
    src/windowglass.h
)
set_target_properties(cristalstyle PROPERTIES POSITION_INDEPENDENT_CODE ON)
target_include_directories(cristalstyle PUBLIC src)
target_link_libraries(cristalstyle
    PUBLIC
        KF6::WindowSystem
        Qt6::Widgets
)

qt_add_plugin(LuciusCristalStyle
    CLASS_NAME CristalPlugin
    src/plugin.cpp
    src/plugin.h
)
target_compile_definitions(LuciusCristalStyle PRIVATE CRISTAL_UNION="${CRISTAL_UNION}")
target_link_libraries(LuciusCristalStyle PRIVATE cristalstyle)
set_target_properties(LuciusCristalStyle PROPERTIES PREFIX "")

install(TARGETS LuciusCristalStyle LIBRARY DESTINATION "${QT6_INSTALL_PLUGINS}/styles")

# Says which style the programs get. The image runs it while it is built, and does not keep it.
qt_add_executable(cristal-check src/check.cpp)
target_link_libraries(cristal-check PRIVATE Qt6::Widgets)
install(TARGETS cristal-check RUNTIME DESTINATION "${CMAKE_INSTALL_LIBEXECDIR}")

include(CTest)
if(BUILD_TESTING)
    add_subdirectory(tests)
endif()
