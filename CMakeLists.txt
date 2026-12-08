cmake_minimum_required(VERSION 3.20)
project(ga2_recomp LANGUAGES CXX)

find_package(Python3 3.10 REQUIRED COMPONENTS Interpreter)
set(GA2_ROM "${CMAKE_CURRENT_SOURCE_DIR}/ga2.zip" CACHE FILEPATH "Golden Axe System 32 ROM archive")
get_filename_component(GA2_ROM "${GA2_ROM}" ABSOLUTE BASE_DIR "${CMAKE_CURRENT_SOURCE_DIR}")
set(runtime_dir "${CMAKE_CURRENT_SOURCE_DIR}/build")
set(generated_dir "${CMAKE_CURRENT_BINARY_DIR}/generated")
set(tools "${CMAKE_CURRENT_SOURCE_DIR}/tools")

add_custom_command(
    OUTPUT "${generated_dir}/reset.cpp" "${generated_dir}/program.bin"
    COMMAND "${CMAKE_COMMAND}" -E make_directory "${generated_dir}"
    COMMAND "${Python3_EXECUTABLE}" "${tools}/recompile.py" "${GA2_ROM}"
        "${generated_dir}/reset.cpp" --image "${generated_dir}/program.bin" --partitioned
    DEPENDS "${GA2_ROM}" "${tools}/recompile.py" "${tools}/ga2_rom.py" "${tools}/ga2_manifest.json"
    VERBATIM)
add_custom_command(
    OUTPUT "${generated_dir}/v25_startup.h"
    COMMAND "${CMAKE_COMMAND}" -E make_directory "${generated_dir}"
    COMMAND "${Python3_EXECUTABLE}" "${tools}/lift_v25_startup.py" "${GA2_ROM}" "${generated_dir}/v25_startup.h"
    DEPENDS "${GA2_ROM}" "${tools}/lift_v25_startup.py" "${tools}/ga2_v25.py"
        "${tools}/ga2_rom.py" "${tools}/ga2_manifest.json"
    VERBATIM)
add_custom_target(ga2_program ALL
    COMMAND "${CMAKE_COMMAND}" -E make_directory "${runtime_dir}"
    COMMAND "${CMAKE_COMMAND}" -E copy_if_different "${generated_dir}/program.bin" "${runtime_dir}/program.bin"
    DEPENDS "${generated_dir}/program.bin"
    VERBATIM)

add_custom_target(ga2_v25_startup DEPENDS "${generated_dir}/v25_startup.h")
add_executable(ga2_boot src/main.cpp "${generated_dir}/reset.cpp")
add_dependencies(ga2_boot ga2_program ga2_v25_startup)
target_compile_features(ga2_boot PRIVATE cxx_std_20)
target_include_directories(ga2_boot PRIVATE src "${generated_dir}")
# Suppress multi-config generator subdirectories so Python can find the executable.
set_target_properties(ga2_boot PROPERTIES RUNTIME_OUTPUT_DIRECTORY "$<1:${runtime_dir}/native>")
if(MSVC)
    set_source_files_properties("${generated_dir}/reset.cpp" PROPERTIES COMPILE_OPTIONS "/Od;/bigobj")
else()
    set_source_files_properties("${generated_dir}/reset.cpp" PROPERTIES COMPILE_OPTIONS "-O0")
endif()

add_custom_target(ga2_prep
    COMMAND "${Python3_EXECUTABLE}" "${tools}/prep_ga2.py" "${GA2_ROM}" --output "${runtime_dir}/roms"
    VERBATIM)

include(CTest)
if(BUILD_TESTING)
    add_executable(ga2_test_machine tests/test_machine.cpp)
    add_executable(ga2_test_web_runtime tests/test_web_runtime.cpp)
    add_dependencies(ga2_test_web_runtime ga2_v25_startup)
    foreach(target ga2_test_machine ga2_test_web_runtime)
        target_compile_features(${target} PRIVATE cxx_std_20)
        target_include_directories(${target} PRIVATE src "${generated_dir}")
        if(MSVC)
            target_compile_options(${target} PRIVATE /UNDEBUG)
            target_link_options(${target} PRIVATE /STACK:8388608)
        elseif(WIN32 AND CMAKE_CXX_SIMULATE_ID STREQUAL "MSVC")
            target_compile_options(${target} PRIVATE -UNDEBUG)
            target_link_options(${target} PRIVATE -Xlinker /STACK:8388608)
        elseif(WIN32)
            target_compile_options(${target} PRIVATE -UNDEBUG)
            target_link_options(${target} PRIVATE -Wl,--stack,8388608)
        else()
            target_compile_options(${target} PRIVATE -UNDEBUG)
        endif()
    endforeach()
    add_test(NAME rom COMMAND "${Python3_EXECUTABLE}" "${tools}/prep_ga2.py" "${GA2_ROM}" --verify-only)
    add_test(NAME python COMMAND "${Python3_EXECUTABLE}" -m unittest discover -s tests)
    add_test(NAME machine COMMAND ga2_test_machine)
    add_test(NAME web_runtime COMMAND ga2_test_web_runtime)
    add_test(NAME reset COMMAND ga2_boot --check)
    add_test(NAME gameplay_roms COMMAND "${Python3_EXECUTABLE}" "${tools}/prep_ga2.py" "${GA2_ROM}" --output "${runtime_dir}/roms")
    add_test(NAME gameplay_regressions COMMAND "${Python3_EXECUTABLE}" "${tools}/check_gameplay_regressions.py" --exe "$<TARGET_FILE:ga2_boot>")
    set_tests_properties(gameplay_roms PROPERTIES FIXTURES_SETUP gameplay_roms)
    set_tests_properties(gameplay_regressions PROPERTIES FIXTURES_REQUIRED gameplay_roms)
    set_tests_properties(rom python machine web_runtime reset gameplay_roms gameplay_regressions PROPERTIES WORKING_DIRECTORY "${CMAKE_CURRENT_SOURCE_DIR}")
endif()
