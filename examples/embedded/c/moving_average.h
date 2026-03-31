/**
 * @file  moving_average.h
 * @brief Moving average (FIR box filter) — ARM Cortex-M3/M4/M33, CMSIS-DSP
 *
 * Design
 * ------
 *   Computes a causal N-point moving average:
 *     y[n] = (x[n] + x[n-1] + ... + x[n-N+1]) / N
 *
 *   Implemented as an N-tap FIR filter with uniform coefficients 1/N using
 *   arm_fir_f32.  This is equivalent to a boxcar/rectangular window FIR.
 *
 *   Default parameters:
 *     N  = 16 taps
 *     fs = 1000 Hz  →  window ≈ 16 ms
 *     All FIR coefficients = 0.0625 (= 1/16)
 *
 * Notes
 * -----
 * - Since all coefficients are equal, reversal for CMSIS has no effect.
 * - The moving average has a linear phase response (symmetric FIR).
 * - Frequency response: sinc-like with nulls at integer multiples of fs/N.
 *   At fs=1000, N=16 → first null at 62.5 Hz.
 * - For a sharper lowpass, use fir_lowpass (windowed sinc) instead.
 */

#ifndef MOVING_AVERAGE_H
#define MOVING_AVERAGE_H

#include <stdint.h>
#include "moving_average_coeffs.h"   /* AUTO-GENERATED: macros + coefficients */

#ifdef __cplusplus
extern "C" {
#endif

/* ---------- instance struct ---------------------------------------------- */
typedef struct {
    arm_fir_instance_f32 inst;
    float32_t state[MA_NUM_TAPS + MA_BLOCK_SIZE - 1U];
} moving_avg_t;

/* ---------- API ---------------------------------------------------------- */
void moving_avg_init(moving_avg_t *filt);
void moving_avg_process(moving_avg_t *filt,
                        const float32_t *p_src,
                        float32_t *p_dst,
                        uint32_t block_size);
void moving_avg_reset(moving_avg_t *filt);

#ifdef __cplusplus
}
#endif

#endif /* MOVING_AVERAGE_H */
