/**
 * @file  iir_bandpass_sos.c
 * @brief IIR Butterworth bandpass SOS implementation — ARM Cortex-M3/M4/M33
 *
 * Coefficients generated with:
 *   from scipy.signal import butter
 *   sos = butter(3, [20.0, 300.0], btype='bandpass', fs=2000.0, output='sos')
 *
 * butter(N=3, ...) with btype='bandpass' produces a total 6th-order filter
 * (bandpass transformation doubles the prototype order).
 *
 * scipy SOS form per stage [b0, b1, b2, a0, a1, a2] with a0=1:
 *   Stage 1: [+0.04187683, +0.08375366, +0.04187683,  1, -0.88890960, +0.47041126]
 *   Stage 2: [+1.00000000, +0.00000000, -1.00000000,  1, -1.31715392, +0.36002215]
 *   Stage 3: [+1.00000000, -2.00000000, +1.00000000,  1, -1.93933924, +0.94337838]
 *
 * CMSIS DF1 form — a1,a2 signs negated:
 *   {b0, b1, b2, -a1_scipy, -a2_scipy}
 */

/* Coefficients are in iir_bandpass_sos_coeffs.h (AUTO-GENERATED — regen with ftb embed). */
#include "iir_bandpass_sos.h"
#include <string.h>

void iir_bp_init(iir_bp_t *filt)
{
    if (filt == NULL) { return; }
    memset(filt->state, 0, sizeof(filt->state));
    arm_biquad_cascade_df1_init_f32(&filt->inst,
                                    IIR_BP_NUM_STAGES,
                                    iir_bp_coeffs,
                                    filt->state);
}

void iir_bp_process(iir_bp_t *filt,
                    const float32_t *p_src,
                    float32_t *p_dst,
                    uint32_t block_size)
{
    if ((filt == NULL) || (p_src == NULL) || (p_dst == NULL) || (block_size == 0U)) {
        return;
    }
    arm_biquad_cascade_df1_f32(&filt->inst, p_src, p_dst, block_size);
}

void iir_bp_reset(iir_bp_t *filt)
{
    if (filt == NULL) { return; }
    memset(filt->state, 0, sizeof(filt->state));
}
