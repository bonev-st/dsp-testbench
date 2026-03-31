/**
 * @file  energy_detector.c
 * @brief RMS energy detector implementation — ARM Cortex-M3/M4/M33
 *
 * Uses arm_rms_f32() from CMSIS-DSP statistics functions.
 *
 * arm_rms_f32 computes:
 *   RMS = sqrt( (1/N) * sum_{n=0}^{N-1} x[n]^2 )
 *
 * For a combined bandpass ratio detector, chain this after iir_bp:
 *
 *   float32_t buf_full[ENERGY_DET_WINDOW_SIZE];
 *   float32_t buf_bp[ENERGY_DET_WINDOW_SIZE];
 *   float32_t rms_full, rms_bp;
 *
 *   iir_bp_process(&g_bp, adc_buf, buf_bp, ENERGY_DET_WINDOW_SIZE);
 *   energy_det_rms(adc_buf, &rms_full);   // raw input
 *   energy_det_rms(buf_bp,  &rms_bp);     // bandpass output
 *
 *   float32_t ratio = rms_bp / (rms_full + 1e-9f);
 *   if (rms_bp > ENERGY_DET_THRESHOLD && ratio > 0.85f) {
 *       // thunder candidate
 *   }
 */

#include "energy_detector.h"

void energy_det_process(const float32_t *p_src,
                        float32_t threshold,
                        energy_result_t *result)
{
    if ((p_src == NULL) || (result == NULL)) { return; }

    arm_rms_f32(p_src, ENERGY_DET_WINDOW_SIZE, &result->rms);
    result->detected = (result->rms > threshold) ? 1U : 0U;
}

void energy_det_rms(const float32_t *p_src, float32_t *rms_out)
{
    if ((p_src == NULL) || (rms_out == NULL)) { return; }
    arm_rms_f32(p_src, ENERGY_DET_WINDOW_SIZE, rms_out);
}
