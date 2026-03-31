/**
 * @file  fir_lowpass.c
 * @brief FIR lowpass filter implementation — ARM Cortex-M3/M4/M33
 *
 * Coefficients generated with:
 *   from scipy.signal import firwin
 *   h = firwin(51, 100.0 / 500.0, window='hamming')
 *   # CMSIS requires time-reversed storage: h[::-1]
 *
 * The filter is symmetric (linear phase), so h[::-1] == h numerically,
 * but we store them reversed to follow the CMSIS convention.
 */

/* Coefficients are in fir_lowpass_coeffs.h (AUTO-GENERATED — regen with ftb embed). */
#include "fir_lowpass.h"
#include <string.h>

/* ---------- public API --------------------------------------------------- */

void fir_lp_init(fir_lp_t *filt)
{
    if (filt == NULL) { return; }
    memset(filt->state, 0, sizeof(filt->state));
    arm_fir_init_f32(&filt->inst,
                     FIR_LP_NUM_TAPS,
                     fir_lp_coeffs,
                     filt->state,
                     FIR_LP_BLOCK_SIZE);
}

void fir_lp_process(fir_lp_t *filt,
                    const float32_t *p_src,
                    float32_t *p_dst,
                    uint32_t block_size)
{
    if ((filt == NULL) || (p_src == NULL) || (p_dst == NULL) || (block_size == 0U)) {
        return;
    }
    arm_fir_f32(&filt->inst, p_src, p_dst, block_size);
}

void fir_lp_reset(fir_lp_t *filt)
{
    if (filt == NULL) { return; }
    memset(filt->state, 0, sizeof(filt->state));
}
