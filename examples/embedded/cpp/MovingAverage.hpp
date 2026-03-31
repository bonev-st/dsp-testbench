/**
 * @file  MovingAverage.hpp
 * @brief Moving average (FIR box filter) C++ wrapper — ARM Cortex-M3/M4/M33
 *
 * Computes an N-point causal moving average using arm_fir_f32.
 * All N coefficients are equal to 1/N.
 *
 * @tparam N_TAPS      Window length (number of taps).
 * @tparam BLOCK_SIZE  Samples processed per call to process().
 *
 * Frequency response:
 *   |H(f)| = |sin(N·π·f/fs)| / (N·|sin(π·f/fs)|)
 *
 *   For N=16, fs=1000 Hz:  first null at 62.5 Hz, 3 dB point ≈ 28 Hz.
 *
 * For a sharper response use FirLowpass100Hz (windowed-sinc) instead.
 *
 * Usage
 * -----
 * @code
 *   static MovingAverage<16, 64> g_ma;   // N=16 taps, block=64
 *   g_ma.process(adc_in, smooth_out, 64);
 * @endcode
 */

#ifndef MOVING_AVERAGE_HPP
#define MOVING_AVERAGE_HPP

#include <cstdint>
#include <cstring>
#include <array>
#include "arm_math.h"

/**
 * @brief N-tap moving average filter backed by arm_fir_f32.
 */
template<uint16_t N_TAPS, uint32_t BLOCK_SIZE>
class MovingAverage {
public:
    MovingAverage()
    {
        /* All coefficients = 1/N.  Reversed storage = same (all equal). */
        constexpr float32_t coeff = 1.0f / static_cast<float32_t>(N_TAPS);
        coeffs_.fill(coeff);

        reset();
        arm_fir_init_f32(&inst_, N_TAPS, coeffs_.data(), state_, BLOCK_SIZE);
    }

    MovingAverage(const MovingAverage &)            = delete;
    MovingAverage &operator=(const MovingAverage &) = delete;

    /**
     * @brief Process one block of samples.
     * @param p_src      Input buffer  (length >= block_size).
     * @param p_dst      Output buffer (length >= block_size).
     * @param block_size Samples to process.
     */
    void process(const float32_t *p_src, float32_t *p_dst, uint32_t block_size)
    {
        arm_fir_f32(&inst_, p_src, p_dst, block_size);
    }

    /** @brief Zero the internal delay line. */
    void reset()
    {
        std::memset(state_, 0, sizeof(state_));
    }

    /** @brief Return the tap count. */
    static constexpr uint16_t numTaps()  { return N_TAPS; }
    /** @brief Return the block size. */
    static constexpr uint32_t blockSize(){ return BLOCK_SIZE; }

private:
    arm_fir_instance_f32                    inst_{};
    std::array<float32_t, N_TAPS>           coeffs_{};
    float32_t                               state_[N_TAPS + BLOCK_SIZE - 1U]{};
};

/** Pre-configured 16-tap moving average, block size 64. */
using MovingAverage16 = MovingAverage<16U, 64U>;

#endif /* MOVING_AVERAGE_HPP */
