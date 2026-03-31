/**
 * @file  fir_lowpass.h
 * @brief FIR lowpass filter — ARM Cortex-M3/M4/M33, CMSIS-DSP
 *
 * Design
 * ------
 *   Type     : FIR windowed-sinc (Hamming)
 *   Subtype  : lowpass
 *   Cutoff   : 100 Hz
 *   Sample rate: 1000 Hz
 *   Taps     : 51 (odd — required for highpass; good practice for lowpass too)
 *
 * Usage
 * -----
 *   fir_lp_t g_fir;
 *
 *   void app_init(void) {
 *       fir_lp_init(&g_fir);
 *   }
 *
 *   void app_process(const float32_t *in, float32_t *out) {
 *       fir_lp_process(&g_fir, in, out, FIR_LP_BLOCK_SIZE);
 *   }
 *
 * Notes
 * -----
 * - CMSIS arm_fir_f32 stores coefficients in TIME-REVERSED order:
 *   {h[N-1], h[N-2], ..., h[1], h[0]}.  The array in fir_lowpass.c is
 *   already stored in that order.
 * - State buffer size = numTaps + blockSize - 1.
 *   Change FIR_LP_BLOCK_SIZE to match your application's DMA block size.
 */

#ifndef FIR_LOWPASS_H
#define FIR_LOWPASS_H

#include <stdint.h>
#include "fir_lowpass_coeffs.h"   /* AUTO-GENERATED: macros + coefficients   */

#ifdef __cplusplus
extern "C" {
#endif

/* ---------- instance struct ---------------------------------------------- */
/**
 * @brief FIR lowpass filter instance.
 *
 * Embed one of these in your application context or declare it static.
 * The state array holds the delay line; do not modify it after init.
 */
typedef struct {
    arm_fir_instance_f32 inst;
    float32_t state[FIR_LP_NUM_TAPS + FIR_LP_BLOCK_SIZE - 1U];
} fir_lp_t;

/* ---------- API ---------------------------------------------------------- */

/**
 * @brief Initialise the FIR lowpass filter.
 * @param filt  Pointer to filter instance (must not be NULL).
 */
void fir_lp_init(fir_lp_t *filt);

/**
 * @brief Process one block of samples.
 * @param filt       Filter instance.
 * @param p_src      Input sample buffer  (length >= block_size).
 * @param p_dst      Output sample buffer (length >= block_size).
 * @param block_size Number of samples to process. Must be a multiple of
 *                   the value used during arm_fir_init_f32 on Cortex-M4
 *                   with the DSP extension (4 samples/cycle unrolling).
 *                   Any value works on M3.
 */
void fir_lp_process(fir_lp_t *filt,
                    const float32_t *p_src,
                    float32_t *p_dst,
                    uint32_t block_size);

/**
 * @brief Reset internal state (delay line) to zero.
 * @param filt  Filter instance.
 */
void fir_lp_reset(fir_lp_t *filt);

#ifdef __cplusplus
}
#endif

#endif /* FIR_LOWPASS_H */
