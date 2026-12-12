add_library(sensors)
target_sources(sensors
  PUBLIC
    FILE_SET library_public_headers TYPE HEADERS
    BASE_DIRS ${CMAKE_CURRENT_SOURCE_DIR}/include
    FILES
      include/zeta.hpp
  PRIVATE
    FILE_SET library_private_headers TYPE HEADERS
    FILES
    FILE_SET SOURCES
    FILES
      zeta.cpp
)
target_include_directories(sensors PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include)

set_target_properties(sensors PROPERTIES CXX_STANDARD 20)
