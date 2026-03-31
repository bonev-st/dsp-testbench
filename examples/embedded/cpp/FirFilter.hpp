/**
 * @file  FirFilter.hpp
 * @brief FIR filter C++ wrapper — ARM Cortex-M3/M4/M33, CMSIS-DSP
 *
 * Template parameters allow the compiler to allocate the state buffer on the
 * stack (or in static storage), avoiding any dynamic memory allocation.
 *
 * @tparam N_TAPS      Number of filter taps.
 * @tparam BLOCK_SIZE  Samples processed per call to process().
 *
 * Usage
 * -----
 * @code
 *   // Instantiate at file scope or inside a class
 *   static FirFilter<FIR_LP_NUM_TAPS, 64> g_fir(fir_lp_coeffs_reversed);
 *
 *   void process_block(const float *in, float *out) {
 *       g_fir.process(in, out, 64);
 *   }
 * @endcode
 *
 * Coefficient order
 * -----------------
 * CMSIS arm_fir_f32 expects coefficients in TIME-REVERSED order:
 *   {h[N-1], h[N-2], ..., h[0]}
 * Use coeff_gen.py to generate correctly ordered arrays.
 *
 * Concrete specialisations (ready to use)
 * ----------------------------------------
 * - FirLowpass100Hz  : 51-tap Hamming lowpass, fc=100 Hz, fs=1000 Hz
 */

#ifndef FIR_FILTER_HPP
#define FIR_FILTER_HPP

#include <cstdint>
#include <cstring>
#include "arm_math.h"
#include "FirFilter_coeffs.hpp"

/**
 * @brief Generic FIR filter backed by arm_fir_f32.
 */
template<uint16_t N_TAPS, uint32_t BLOCK_SIZE>
class FirFilter {
public:
    /**
     * @brief Construct and initialise the filter.
     * @param coeffs  Pointer to coefficient array in time-reversed order
     *                (must remain valid for the lifetime of this object).
     */
    explicit FirFilter(const float32_t *coeffs) : coeffs_(coeffs)
    {
        reset();
        arm_fir_init_f32(&inst_, N_TAPS, coeffs_, state_, BLOCK_SIZE);
    }

    FirFilter(const FirFilter &)            = delete;
    FirFilter &operator=(const FirFilter &) = delete;

    /**
     * @brief Process one block of samples.
     * @param p_src      Input buffer  (length >= block_size).
     * @param p_dst      Output buffer (length >= block_size).
     * @param block_size Samples to process (should equal BLOCK_SIZE).
     */
    void process(const float32_t *p_src, float32_t *p_dst, uint32_t block_size)
    {
        arm_fir_f32(&inst_, p_src, p_dst, block_size);
    }

    /** @brief Zero the delay-line state. */
    void reset()
    {
        std::memset(state_, 0, sizeof(state_));
    }

    /** @brief Return the number of taps. */
    static constexpr uint16_t numTaps()  { return N_TAPS; }
    /** @brief Return the configured block size. */
    static constexpr uint32_t blockSize(){ return BLOCK_SIZE; }

private:
    arm_fir_instance_f32 inst_{};
    const float32_t *const coeffs_;
    float32_t state_[N_TAPS + BLOCK_SIZE - 1U]{};
};


/* ── Concrete specialisation ─────────────────────────────────────────────── */

/**
 * @brief 51-tap Hamming FIR lowpass, fc=100 Hz, fs=1000 Hz.
 *
 * Construct with the extern coefficient array defined in FirFilter.cpp:
 * @code
 *   FirLowpass100Hz g_lp;
 * @endcode
 */
class FirLowpass100Hz : public FirFilter<FIR_LP_NUM_TAPS_CPP, FIR_LP_BLOCK_SIZE_CPP> {
public:
    FirLowpass100Hz();
};

#endif /* FIR_FILTER_HPP */
