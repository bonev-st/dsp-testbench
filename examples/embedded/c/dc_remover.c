/**
 * @file  dc_remover.c
 * @brief DC remover implementation — ARM Cortex-M3/M4/M33
 *
 * Transfer function:
 *   H(z) = (1 - z^-1) / (1 - R*z^-1)
 *   R = exp(-2*pi*fc/fs) = exp(-2*pi*10/1000) ≈ 0.9391013674
 *
 * Difference equation:
 *   y[n] = x[n] - x[n-1] + R*y[n-1]
 *
 * As a biquad (1 stage, with b2=0 and a2=0):
 *   b = {1, -1, 0}
 *   a_scipy = {1, -R, 0}   →   a_cmsis = {+R, 0}   (sign negated)
 *
 * CMSIS coefficient array: {b0, b1, b2, a1_cmsis, a2_cmsis}
 *                           { 1, -1,  0,        R,         0}
 */

/* Coefficients are in dc_remover_coeffs.h (AUTO-GENERATED — regen with ftb embed). */
#include "dc_remover.h"
#include <string.h>

void dc_rem_init(dc_rem_t *filt)
{
    if (filt == NULL) { return; }
    memset(filt->state, 0, sizeof(filt->state));
    arm_biquad_cascade_df1_init_f32(&filt->inst,
                                    1U,
                                    dc_rem_coeffs,
                                    filt->state);
}

void dc_rem_process(dc_rem_t *filt,
                    const float32_t *p_src,
                    float32_t *p_dst,
                    uint32_t block_size)
{
    if ((filt == NULL) || (p_src == NULL) || (p_dst == NULL) || (block_size == 0U)) {
        return;
    }
    arm_biquad_cascade_df1_f32(&filt->inst, p_src, p_dst, block_size);
}

void dc_rem_reset(dc_rem_t *filt)
{
    if (filt == NULL) { return; }
    memset(filt->state, 0, sizeof(filt->state));
}
