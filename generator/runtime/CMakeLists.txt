cmake_minimum_required(VERSION 3.16)
project(FREQMEDRuntime LANGUAGES C)
# Explicit portable source closure of the qualified iOS build. No hardware backend.
add_library(freqmed_runtime STATIC
    core/generator_core.c
    core/output_hard_denied.c
    core/em_device_contract.c
    core/integration.c
    core/session.c
    core/session_clock.c
    core/binding.c
    core/monitor.c
    core/recovery.c
    core/readiness.c
    core/assembly.c
    core/digital_signal.c
    core/lifecycle.c
    core/transport.c
    core/rt_queue.c
    core/output_resource.c
    core/interlock.c
    core/duplex.c
    core/runtime.c
    policy/binding.c
    bridge/r63_bridge.c
)
set_target_properties(freqmed_runtime PROPERTIES C_STANDARD 11 C_STANDARD_REQUIRED YES C_EXTENSIONS NO)
target_include_directories(freqmed_runtime PUBLIC "${CMAKE_CURRENT_SOURCE_DIR}/core" "${CMAKE_CURRENT_SOURCE_DIR}/bridge")
if(MSVC)
    target_compile_options(freqmed_runtime PRIVATE /W4)
else()
    target_compile_options(freqmed_runtime PRIVATE -Wall -Wextra -Werror -pedantic)
    if(NOT APPLE)
        target_link_libraries(freqmed_runtime PUBLIC m)
    endif()
endif()
# A link consumer of the consolidated ABI, not a replay of the four iOS tests.
add_executable(freqmed_link_probe tests/link_probe.c)
target_link_libraries(freqmed_link_probe PRIVATE freqmed_runtime)
set_target_properties(freqmed_link_probe PROPERTIES C_STANDARD 11 C_STANDARD_REQUIRED YES C_EXTENSIONS NO)
enable_testing()
if(NOT CMAKE_CROSSCOMPILING)
    add_test(NAME consolidated_abi_link COMMAND freqmed_link_probe)
endif()
