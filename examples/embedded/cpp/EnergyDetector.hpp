/**
 * @file  EnergyDetector.hpp
 * @brief RMS energy detector C++ wrapper — ARM Cortex-M3/M4/M33, CMSIS-DSP
 *
 * Computes the RMS energy of a fixed-length sample block and compares it
 * against a threshold.  Backed by CMSIS arm_rms_f32.
 *
 * @tparam WINDOW_SIZE  Number of samples in the RMS window.
 *
 * Typical usage (bandpass ratio detector)
 * ----------------------------------------
 * @code
 *   static IirBandpass20_300  g_bp;
 *   static EnergyDetector<64> g_ed_full;
 *   static EnergyDetector<64> g_ed_bp;
 *
 *   float32_t buf_bp[64];
 *   float32_t rms_full, rms_bp;
 *
 *   g_bp.process(adc_buf, buf_bp, 64);
 *   rms_full = g_ed_full.rms(adc_buf);
 *   rms_bp   = g_ed_bp.rms(buf_bp);
 *
 *   float32_t ratio = rms_bp / (rms_full + 1e-9f);
 *   bool thunder = (rms_bp > 0.1f) && (ratio > 0.85f);
 * @endcode
 */

#ifndef ENERGY_DETECTOR_HPP
#define ENERGY_DETECTOR_HPP

#include <cstdint>
#include "arm_math.h"

/** @brief Result of one energy detection step. */
struct EnergyResult {
    float32_t rms;       /**< RMS value of the processed window.            */
    bool      detected;  /**< true if RMS exceeded the given threshold.     */
};

/**
 * @brief RMS energy detector over a fixed-length window.
 *
 * @tparam WINDOW_SIZE  Samples per RMS window (must be > 0).
 */
template<uint32_t WINDOW_SIZE>
class EnergyDetector {
public:
    EnergyDetector() = default;

    /**
     * @brief Compute RMS and test against threshold.
     * @param p_src     Input sample buffer (length >= WINDOW_SIZE).
     * @param threshold Detection threshold.
     * @return EnergyResult with rms and detected fields.
     */
    EnergyResult detect(const float32_t *p_src, float32_t threshold) const
    {
        EnergyResult r{};
        arm_rms_f32(p_src, WINDOW_SIZE, &r.rms);
        r.detected = (r.rms > threshold);
        return r;
    }

    /**
     * @brief Compute RMS only (no threshold comparison).
     * @param p_src  Input sample buffer (length >= WINDOW_SIZE).
     * @return RMS value.
     */
    float32_t rms(const float32_t *p_src) const
    {
        float32_t result{};
        arm_rms_f32(p_src, WINDOW_SIZE, &result);
        return result;
    }

    /**
     * @brief Compute sum of squares (arm_power_f32) — unnormalised energy.
     * @param p_src  Input sample buffer (length >= WINDOW_SIZE).
     * @return Sum of x[n]^2 over WINDOW_SIZE.
     */
    float32_t power(const float32_t *p_src) const
    {
        float32_t result{};
        arm_power_f32(p_src, WINDOW_SIZE, &result);
        return result;
    }

    /** @brief Return the configured window size. */
    static constexpr uint32_t windowSize() { return WINDOW_SIZE; }
};

/** Pre-configured 64-sample RMS detector (threshold must be passed at runtime). */
using EnergyDetector64 = EnergyDetector<64U>;

#endif /* ENERGY_DETECTOR_HPP */
