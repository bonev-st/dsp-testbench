/**
 * @file  iir_bandpass_sos.h
 * @brief IIR Butterworth bandpass filter (SOS) — ARM Cortex-M3/M4/M33
 *
 * Design
 * ------
 *   Type     : Butterworth IIR bandpass, total order 6 (proto order 3)
 *   Passband : 20 Hz – 300 Hz
 *   Sample rate: 2000 Hz
 *   Stages   : 3 second-order sections (biquad cascade DF1)
 *
 * Background
 * ----------
 * scipy.signal.butter(N=3, [20, 300], btype='bandpass', output='sos') produces
 * a total 6th-order filter (bandpass doubles the prototype order).  The SOS
 * form is the recommended realisation for embedded IIR: it avoids the
 * catastrophic cancellation that occurs with high-order B/A polynomials.
 *
 * Coefficient format
 * ------------------
 * Per stage (5 values): {b0, b1, b2, a1_cmsis, a2_cmsis}
 * where a_cmsis = -a_scipy (sign inverted to match CMSIS addition convention).
 *
 * State layout per stage: {x[n-1], x[n-2], y[n-1], y[n-2]} → 4 per stage.
 *
 * Regenerating coefficients
 * -------------------------
 * Run coeff_gen.py in this directory to re-derive coefficients for any
 * sample rate or passband.
 */

#ifndef IIR_BANDPASS_SOS_H
#define IIR_BANDPASS_SOS_H

#include <stdint.h>
#include "iir_bandpass_sos_coeffs.h"   /* AUTO-GENERATED: macros + coefficients */

#ifdef __cplusplus
extern "C" {
#endif

/* ---------- instance struct ---------------------------------------------- */
typedef struct {
    arm_biquad_casd_df1_inst_f32 inst;
    float32_t state[IIR_BP_NUM_STAGES * 4U];
} iir_bp_t;

/* ---------- API ---------------------------------------------------------- */
void iir_bp_init(iir_bp_t *filt);
void iir_bp_process(iir_bp_t *filt,
                    const float32_t *p_src,
                    float32_t *p_dst,
                    uint32_t block_size);
void iir_bp_reset(iir_bp_t *filt);

#ifdef __cplusplus
}
#endif

#endif /* IIR_BANDPASS_SOS_H */
