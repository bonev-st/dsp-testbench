/**
 * @file  iir_butterworth.c
 * @brief IIR Butterworth filter implementation — ARM Cortex-M3/M4/M33
 *
 * Coefficients generated with:
 *   from scipy.signal import butter
 *
 *   # Lowpass fc=100 Hz, fs=1000 Hz, order 4
 *   sos_lp = butter(4, 100.0/500.0, btype='lowpass', output='sos')
 *
 *   # Highpass fc=200 Hz, fs=8000 Hz, order 4
 *   sos_hp = butter(4, 200.0/4000.0, btype='highpass', output='sos')
 *
 * CMSIS sign convention
 * ---------------------
 * Standard difference equation:
 *   y[n] = b0*x[n] + b1*x[n-1] + b2*x[n-2] - a1*y[n-1] - a2*y[n-2]
 *
 * CMSIS arm_biquad_cascade_df1_f32 adds the feedback coefficients, so:
 *   a1_cmsis = -a1_scipy
 *   a2_cmsis = -a2_scipy
 *
 * Coefficient layout per stage:
 *   {b0, b1, b2, a1_cmsis, a2_cmsis}
 */

#include "iir_butterworth.h"
#include <string.h>

/* Coefficients are in iir_butterworth_coeffs.h (AUTO-GENERATED — regen with ftb embed). */

/* ---------- lowpass API -------------------------------------------------- */

void iir_butter_lp_init(iir_butter_lp_t *filt)
{
    if (filt == NULL) { return; }
    memset(filt->state, 0, sizeof(filt->state));
    arm_biquad_cascade_df1_init_f32(&filt->inst,
                                    IIR_BUTTER_NUM_STAGES,
                                    iir_lp_coeffs,
                                    filt->state);
}

void iir_butter_lp_process(iir_butter_lp_t *filt,
                            const float32_t *p_src,
                            float32_t *p_dst,
                            uint32_t block_size)
{
    if ((filt == NULL) || (p_src == NULL) || (p_dst == NULL) || (block_size == 0U)) {
        return;
    }
    arm_biquad_cascade_df1_f32(&filt->inst, p_src, p_dst, block_size);
}

void iir_butter_lp_reset(iir_butter_lp_t *filt)
{
    if (filt == NULL) { return; }
    memset(filt->state, 0, sizeof(filt->state));
}

/* ---------- highpass API ------------------------------------------------- */

void iir_butter_hp_init(iir_butter_hp_t *filt)
{
    if (filt == NULL) { return; }
    memset(filt->state, 0, sizeof(filt->state));
    arm_biquad_cascade_df1_init_f32(&filt->inst,
                                    IIR_BUTTER_NUM_STAGES,
                                    iir_hp_coeffs,
                                    filt->state);
}

void iir_butter_hp_process(iir_butter_hp_t *filt,
                            const float32_t *p_src,
                            float32_t *p_dst,
                            uint32_t block_size)
{
    if ((filt == NULL) || (p_src == NULL) || (p_dst == NULL) || (block_size == 0U)) {
        return;
    }
    arm_biquad_cascade_df1_f32(&filt->inst, p_src, p_dst, block_size);
}

void iir_butter_hp_reset(iir_butter_hp_t *filt)
{
    if (filt == NULL) { return; }
    memset(filt->state, 0, sizeof(filt->state));
}
