/**
 * @file  iir_butterworth.h
 * @brief IIR Butterworth filter (lowpass + highpass) — ARM Cortex-M3/M4/M33
 *
 * Both filters use a biquad cascade in Direct Form I (CMSIS arm_biquad_cascade_df1_f32).
 * SOS form avoids the numerical precision issues of high-order B/A polynomials.
 *
 * Lowpass instance
 * ----------------
 *   Type     : Butterworth IIR lowpass, order 4 (2 SOS stages)
 *   Cutoff   : 100 Hz
 *   Sample rate: 1000 Hz
 *
 * Highpass instance
 * -----------------
 *   Type     : Butterworth IIR highpass, order 4 (2 SOS stages)
 *   Cutoff   : 200 Hz
 *   Sample rate: 8000 Hz
 *
 * CMSIS sign convention
 * ---------------------
 * CMSIS DF1 coefficients per stage: {b0, b1, b2, a1_cmsis, a2_cmsis}
 * where a1_cmsis = -a1_scipy and a2_cmsis = -a2_scipy.
 * The standard difference equation (scipy/MATLAB) subtracts feedback:
 *   y[n] = b0*x[n] + b1*x[n-1] + b2*x[n-2] - a1*y[n-1] - a2*y[n-2]
 * CMSIS adds the coefficients directly, so you must negate a1, a2.
 *
 * State buffer: 4 values per stage {x[n-1], x[n-2], y[n-1], y[n-2]}.
 */

#ifndef IIR_BUTTERWORTH_H
#define IIR_BUTTERWORTH_H

#include <stdint.h>
#include "iir_butterworth_coeffs.h"   /* AUTO-GENERATED: macros + coefficients */

#ifdef __cplusplus
extern "C" {
#endif

/* ---------- lowpass instance --------------------------------------------- */
/** IIR Butterworth lowpass, fc=100 Hz, fs=1000 Hz, order 4 */
typedef struct {
    arm_biquad_casd_df1_inst_f32 inst;
    float32_t state[IIR_BUTTER_NUM_STAGES * 4U];
} iir_butter_lp_t;

void iir_butter_lp_init(iir_butter_lp_t *filt);
void iir_butter_lp_process(iir_butter_lp_t *filt,
                            const float32_t *p_src,
                            float32_t *p_dst,
                            uint32_t block_size);
void iir_butter_lp_reset(iir_butter_lp_t *filt);

/* ---------- highpass instance -------------------------------------------- */
/** IIR Butterworth highpass, fc=200 Hz, fs=8000 Hz, order 4 */
typedef struct {
    arm_biquad_casd_df1_inst_f32 inst;
    float32_t state[IIR_BUTTER_NUM_STAGES * 4U];
} iir_butter_hp_t;

void iir_butter_hp_init(iir_butter_hp_t *filt);
void iir_butter_hp_process(iir_butter_hp_t *filt,
                            const float32_t *p_src,
                            float32_t *p_dst,
                            uint32_t block_size);
void iir_butter_hp_reset(iir_butter_hp_t *filt);

#ifdef __cplusplus
}
#endif

#endif /* IIR_BUTTERWORTH_H */
