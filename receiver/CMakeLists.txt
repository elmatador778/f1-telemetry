cmake_minimum_required(VERSION 3.16)
project(f1_telemetry_receiver CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_BUILD_TYPE Release)
set(CMAKE_CXX_FLAGS_RELEASE "-O3 -march=native")

find_package(PkgConfig REQUIRED)
pkg_check_modules(ZMQ REQUIRED libzmq)

add_executable(f1_receiver udp_receiver.cpp)

target_include_directories(f1_receiver PRIVATE ${ZMQ_INCLUDE_DIRS})
target_link_libraries(f1_receiver PRIVATE ${ZMQ_LIBRARIES})

install(TARGETS f1_receiver DESTINATION bin)
