/**
 * @file  dc_remover.h
 * @brief DC remover (first-order IIR highpass) — ARM Cortex-M3/M4/M33
 *
 * Design
 * ------
 *   Transfer function: H(z) = (1 - z^-1) / (1 - R*z^-1)
 *   R = exp(-2*pi*fc/fs)
 *
 *   Default parameters:
 *     fc = 10 Hz  (highpass cutoff)
 *     fs = 1000 Hz
 *     R  ≈ 0.9391013674
 *
 * Implementation
 * --------------
 * Realised as a single CMSIS biquad stage (DF1) with b2=0, a2=0:
 *   b = {1, -1, 0}
 *   a_scipy = {1, -R, 0}
 *   a_cmsis = {R, 0}  (negated: CMSIS adds feedback)
 *
 * The difference equation is:
 *   y[n] = x[n] - x[n-1] + R*y[n-1]
 *
 * This effectively removes any constant (DC) component while passing
 * AC signals above fc with minimal phase distortion.
 *
 * To change fc/fs, run coeff_gen.py or recompute:
 *   R = expf(-2.0f * (float)M_PI * fc / fs)
 */

#ifndef DC_REMOVER_H
#define DC_REMOVER_H

#include <stdint.h>
#include "dc_remover_coeffs.h"   /* AUTO-GENERATED: macros + coefficients   */

#ifdef __cplusplus
extern "C" {
#endif

/* ---------- instance struct ---------------------------------------------- */
typedef struct {
    arm_biquad_casd_df1_inst_f32 inst;
    float32_t state[1U * 4U];   /**< 4 state vars for 1 biquad stage       */
} dc_rem_t;

/* ---------- API ---------------------------------------------------------- */
void dc_rem_init(dc_rem_t *filt);
void dc_rem_process(dc_rem_t *filt,
                    const float32_t *p_src,
                    float32_t *p_dst,
                    uint32_t block_size);
void dc_rem_reset(dc_rem_t *filt);

#ifdef __cplusplus
}
#endif

#endif /* DC_REMOVER_H */
