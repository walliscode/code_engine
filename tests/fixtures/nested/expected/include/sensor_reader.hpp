/**
 * @file include/sensor_reader.hpp
 * @role public
 */
#pragma once

namespace engine::sensors {

class SensorReader {
public:
    Sample read(std::uint32_t timeout_ms);
};

}  // namespace engine::sensors
