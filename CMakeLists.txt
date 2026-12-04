
# Copyright: (C) 2016 iCub Facility - Istituto Italiano di Tecnologia
# Authors: Ugo Pattacini

cmake_minimum_required(VERSION 3.12)
project(robots-configuration VERSION 2.15.0)

option(BUILD_WITHOUT_DEPENDENCIES "If enabled, permit to install robots-configuration without any dependency on YCM, YARP or ICUBcontrib" OFF)
option(INSTALL_ALL_ROBOTS "Enable installation of all robots" OFF)
set(ROBOT_NAME "$ENV{YARP_ROBOT_NAME}" CACHE PATH "Name of your robot")
set(ROBOT_DIR "${CMAKE_CURRENT_SOURCE_DIR}/${ROBOT_NAME}")
option(BUILD_TESTING "If ON compile tests" OFF)

# Optional list of robots to install and test.
set(ROBOTS_TO_TEST "" CACHE STRING "Semicolon-separated list of robots to test")


if(NOT BUILD_WITHOUT_DEPENDENCIES)
    find_package(YCM REQUIRED)
    find_package(YARP REQUIRED)
    find_package(ICUBcontrib REQUIRED)

    list(APPEND CMAKE_MODULE_PATH ${ICUBCONTRIB_MODULE_PATH})
    include(ICUBcontribOptions)
    include(ICUBcontribHelpers)
    icubcontrib_set_default_prefix()
else()
    if(BUILD_TESTING)
        message(FATAL_ERROR "BUILD_TESTING=ON requires BUILD_WITHOUT_DEPENDENCIES=OFF")
    endif()

    # If we do not have dependencies, we just need to define yarp_install as a simple redirect
    # to CMake's builtin install
    function(yarp_install)
        install(${ARGN})
    endfunction()

    # The only use of ICUBContrib beside setting the default prefix is to
    # set ICUBCONTRIB_ROBOTS_INSTALL_DIR
    include(GNUInstallDirs)
    # CMAKE_INSTALL_DATAROOTDIR is just a fancy (and platform independent) way to refer to share,
    # see https://www.gnu.org/prep/standards/html_node/Directory-Variables.html
    set(ICUBCONTRIB_ROBOTS_INSTALL_DIR "${CMAKE_INSTALL_DATAROOTDIR}/ICUBcontrib/robots")
endif()

if(UNIX)
    find_program(BASH_PROGRAM bash)
    include(CTest)
    enable_testing()
    if(BUILD_TESTING)
        add_subdirectory(tests/dry-run/check-xml)
    endif()
endif()

if(INSTALL_ALL_ROBOTS)
    # List the subdirectories (http://stackoverflow.com/questions/7787823/cmake-how-to-get-the-name-of-all-subdirectories-of-a-directory)
    macro(SUBDIRLIST result curdir)
        file(GLOB children RELATIVE ${curdir} ${curdir}/*)
        set(dirlist "")
        foreach(child ${children})
            if(IS_DIRECTORY ${curdir}/${child})
                list(APPEND dirlist ${child})
            endif()
        endforeach()
        set(${result} ${dirlist})
    endmacro()

    # Get list of models
    subdirlist(subdirs ${CMAKE_CURRENT_SOURCE_DIR})

    # Get list of skipped tests
    file(READ tests/dry-run/skip_tests.txt TEST_SKIPPED)

    # Install each model
    foreach (dir ${subdirs})

        # If a robot list is provided, only install
        # and register tests for the selected robots.
        if(BUILD_TESTING AND NOT "${ROBOTS_TO_TEST}" STREQUAL "")
            if(NOT "${dir}" IN_LIST ROBOTS_TO_TEST)
                continue()
            endif()
        endif()

        message(STATUS "Checking if ${dir}/CMakeLists.txt exists")
        if(EXISTS ${CMAKE_CURRENT_SOURCE_DIR}/${dir}/CMakeLists.txt)
            message(STATUS "Exists")
            add_subdirectory(${dir})
            if(BUILD_TESTING AND BASH_PROGRAM)
                set(test_dryrun_xml_name "dry-run_${dir}_xml")
                add_test(NAME ${test_dryrun_xml_name} COMMAND ${BASH_PROGRAM} ${CMAKE_CURRENT_SOURCE_DIR}/tests/dry-run/dry-run_xml.sh ${dir})
                message(STATUS "Also added test ${test_dryrun_xml_name}")

                set(test_dryrun_dev_name "dry-run_${dir}_dev")
                add_test(NAME ${test_dryrun_dev_name} COMMAND ${BASH_PROGRAM} ${CMAKE_CURRENT_SOURCE_DIR}/tests/dry-run/dry-run_dev.sh ${dir})
                message(STATUS "Also added test ${test_dryrun_dev_name}")

                set_tests_properties(${test_dryrun_xml_name} ${test_dryrun_dev_name} PROPERTIES LABELS "all")

                string(FIND "${TEST_SKIPPED}" "${test_dryrun_xml_name}" TEST_SKIPPED_RES_XML)
                if(${TEST_SKIPPED_RES_XML} EQUAL -1)
                    set_tests_properties(${test_dryrun_xml_name} PROPERTIES LABELS "run")
                else()
                    set_tests_properties(${test_dryrun_xml_name} PROPERTIES LABELS "skip")
                endif()

                string(FIND "${TEST_SKIPPED}" "${test_dryrun_dev_name}" TEST_SKIPPED_RES_DEV)
                if(${TEST_SKIPPED_RES_DEV} EQUAL -1)
                    set_tests_properties(${test_dryrun_dev_name} PROPERTIES LABELS "run")
                else()
                    set_tests_properties(${test_dryrun_dev_name} PROPERTIES LABELS "skip")
                endif()
            endif()
        else()
            message(STATUS "Does not")
        endif()
    endforeach()
else()
    if(ROBOT_NAME)
        if(IS_DIRECTORY ${ROBOT_DIR})
            add_subdirectory(${ROBOT_NAME})
        endif()
    endif()
endif()

# setup symbolic link (on UNIX...)
if("${ROBOT_NAME}" STREQUAL "")
    message(STATUS "No robot name")
else()
    if(EXISTS ${ROBOT_DIR})
        if(UNIX)
            message(STATUS "Setting up symbolic link for ${ROBOT_NAME}")
            install(CODE "execute_process(COMMAND ${CMAKE_COMMAND} -E make_directory ${CMAKE_INSTALL_PREFIX}/${ICUBCONTRIB_ROBOTS_INSTALL_DIR}/${ROBOT_NAME})

                          execute_process(COMMAND ${CMAKE_COMMAND} -E create_symlink ${CMAKE_INSTALL_PREFIX}/${ICUBCONTRIB_ROBOTS_INSTALL_DIR}/${ROBOT_NAME}

                                                                                     ${CMAKE_INSTALL_PREFIX}/${ICUBCONTRIB_ROBOTS_INSTALL_DIR}/default)")
            add_custom_target(robotSymLink ALL COMMAND ${CMAKE_COMMAND} -E create_symlink ${CMAKE_BINARY_DIR}/${ICUBCONTRIB_ROBOTS_INSTALL_DIR}/${ROBOT_NAME}
                                                                                          ${CMAKE_BINARY_DIR}/${ICUBCONTRIB_ROBOTS_INSTALL_DIR}/default
                                           DEPENDS ${CMAKE_BINARY_DIR}/${ICUBCONTRIB_ROBOTS_INSTALL_DIR}/${ROBOT_NAME})
        else()
            message(STATUS "Cannot set up symbolic link for ${ROBOT_NAME} on this OS, please set the YARP_ROBOT_NAME environment variable to ${ROBOT_NAME}")
        endif()
    else()
        message(WARNING "ROBOT_NAME is set to ${ROBOT_NAME} but the ${ROBOT_DIR} directory does not exist")
    endif()
endif()

if(NOT BUILD_WITHOUT_DEPENDENCIES)
    icubcontrib_add_uninstall_target()
endif()
