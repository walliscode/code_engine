/**
 * @file sensor_reader.hpp
 * @role private
 */
#pragma once

namespace engine::sensors {

/**
 * @brief Reads calibrated samples from a sensor.
 */
class SensorReader {
public:
    /**
     * @brief Blocks up to timeout_ms and returns one sample.
     * @param timeout_ms Maximum wait in milliseconds.
     * @return The sample read from the sensor.
     */
    Sample read(std::uint32_t timeout_ms);
};

}  // namespace engine::sensors
