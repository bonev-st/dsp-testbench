/**
 * @file  moving_average.c
 * @brief Moving average implementation — ARM Cortex-M3/M4/M33
 *
 * Implements a 16-tap causal FIR box filter using arm_fir_f32.
 * All 16 coefficients equal 1/16 = 0.0625.
 *
 * CMSIS stores FIR coefficients time-reversed: {h[N-1], ..., h[0]}.
 * Since all coefficients are identical, reversal has no effect.
 *
 * Frequency response:
 *   |H(f)| = |sin(N*pi*f/fs)| / (N * |sin(pi*f/fs)|)
 *
 *   At fs=1000 Hz, N=16:
 *     - 3 dB point ≈ 28 Hz
 *     - First null  = fs/N = 62.5 Hz
 *     - Passband ripple is significant — use fir_lowpass for a flatter response
 */

/* Coefficients are in moving_average_coeffs.h (AUTO-GENERATED — regen with ftb embed). */
#include "moving_average.h"
#include <string.h>

void moving_avg_init(moving_avg_t *filt)
{
    if (filt == NULL) { return; }
    memset(filt->state, 0, sizeof(filt->state));
    arm_fir_init_f32(&filt->inst,
                     MA_NUM_TAPS,
                     ma_coeffs,
                     filt->state,
                     MA_BLOCK_SIZE);
}

void moving_avg_process(moving_avg_t *filt,
                        const float32_t *p_src,
                        float32_t *p_dst,
                        uint32_t block_size)
{
    if ((filt == NULL) || (p_src == NULL) || (p_dst == NULL) || (block_size == 0U)) {
        return;
    }
    arm_fir_f32(&filt->inst, p_src, p_dst, block_size);
}

void moving_avg_reset(moving_avg_t *filt)
{
    if (filt == NULL) { return; }
    memset(filt->state, 0, sizeof(filt->state));
}
