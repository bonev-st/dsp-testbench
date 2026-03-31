/**
 * @file  energy_detector.h
 * @brief RMS energy detector — ARM Cortex-M3/M4/M33, CMSIS-DSP
 *
 * Design
 * ------
 *   Computes the RMS energy of non-overlapping windows of audio samples.
 *   A detection flag is raised when RMS exceeds a configurable threshold.
 *
 *   Default parameters:
 *     window_size = 64 samples
 *     threshold   = 0.1  (normalised float32, full scale = ±1.0)
 *     fs          = 2000 Hz  →  window ≈ 32 ms
 *
 * Algorithm
 * ---------
 *   Uses CMSIS arm_rms_f32() which computes:
 *     RMS = sqrt( sum(x[n]^2) / N )
 *
 *   Optionally call arm_power_f32() to get the unnormalised sum of squares.
 *
 * Two-step detection (recommended)
 * ---------------------------------
 *   1. Absolute threshold: RMS > T_abs
 *   2. Spectral ratio:     RMS_bandpass / RMS_full > T_ratio
 *   3. Persistence:        detection held over multiple consecutive windows
 *
 *   This file provides step 1.  Connect the output of an iir_bp_t
 *   (iir_bandpass_sos) into this detector for step 2.
 */

#ifndef ENERGY_DETECTOR_H
#define ENERGY_DETECTOR_H

#include <stdint.h>
#include "arm_math.h"
#include "energy_detector_coeffs.h"   /* AUTO-GENERATED: WINDOW_SIZE + THRESHOLD */

#ifdef __cplusplus
extern "C" {
#endif

/* ---------- result struct ------------------------------------------------ */
typedef struct {
    float32_t rms;        /**< RMS energy of the last processed window      */
    uint8_t   detected;   /**< 1 = RMS exceeded threshold, 0 = below        */
} energy_result_t;

/* ---------- API ---------------------------------------------------------- */
/**
 * @brief Compute RMS energy over one window and compare to threshold.
 *
 * @param p_src      Input samples (length >= ENERGY_DET_WINDOW_SIZE).
 * @param threshold  Detection threshold (use ENERGY_DET_THRESHOLD or custom).
 * @param result     Output struct filled with rms and detected flag.
 */
void energy_det_process(const float32_t *p_src,
                        float32_t threshold,
                        energy_result_t *result);

/**
 * @brief Compute RMS energy and store in *rms_out.  No threshold comparison.
 * @param p_src    Input samples (length >= ENERGY_DET_WINDOW_SIZE).
 * @param rms_out  Pointer to float32_t that receives the RMS value.
 */
void energy_det_rms(const float32_t *p_src, float32_t *rms_out);

#ifdef __cplusplus
}
#endif

#endif /* ENERGY_DETECTOR_H */
