add_library(sensors)
target_sources(sensors
  PUBLIC
    FILE_SET library_public_headers TYPE HEADERS
    BASE_DIRS ${CMAKE_CURRENT_SOURCE_DIR}/include
    FILES
      include/mid.hpp
      include/omega.hpp
      include/zeta.hpp
  PRIVATE
    FILE_SET library_private_headers TYPE HEADERS
    FILES
      alpha.hpp
      bravo.hpp
    FILE_SET SOURCES
    FILES
      alpha.cpp
      bravo.cpp
      mid.cpp
      omega.cpp
      zeta.cpp
)
target_include_directories(sensors PUBLIC ${CMAKE_CURRENT_SOURCE_DIR}/include)

set_target_properties(sensors PROPERTIES CXX_STANDARD 20)
