/**
 * @file  IirBiquad.hpp
 * @brief IIR biquad cascade (DF1) C++ wrapper — ARM Cortex-M3/M4/M33
 *
 * Wraps arm_biquad_cascade_df1_f32.  Suitable for Butterworth lowpass,
 * highpass, bandpass, DC remover — any filter expressed as SOS stages.
 *
 * @tparam N_STAGES    Number of second-order sections.
 * @tparam BLOCK_SIZE  Samples processed per call to process().
 *
 * Coefficient format per stage (5 values)
 * ----------------------------------------
 * {b0, b1, b2, a1_cmsis, a2_cmsis}
 *
 * CMSIS sign convention: a_cmsis = -a_scipy (feedback is added, not subtracted).
 *
 * State buffer
 * ------------
 * 4 values per stage: {x[n-1], x[n-2], y[n-1], y[n-2]}.
 * Total = 4 * N_STAGES.
 *
 * Concrete specialisations (ready to use)
 * ----------------------------------------
 * - IirLowpass100Hz   : Butterworth LP, fc=100 Hz, fs=1000 Hz, order 4
 * - IirHighpass200Hz  : Butterworth HP, fc=200 Hz, fs=8000 Hz, order 4
 * - IirBandpass20_300 : Butterworth BP, 20-300 Hz, fs=2000 Hz, order 6
 */

#ifndef IIR_BIQUAD_HPP
#define IIR_BIQUAD_HPP

#include <cstdint>
#include <cstring>
#include "arm_math.h"

/**
 * @brief Generic IIR biquad cascade (Direct Form I).
 */
template<uint8_t N_STAGES, uint32_t BLOCK_SIZE>
class IirBiquad {
public:
    /**
     * @brief Construct and initialise the filter.
     * @param coeffs  Pointer to flat coefficient array in CMSIS format:
     *                {b0,b1,b2,a1,a2} × N_STAGES  (5 * N_STAGES values).
     *                Must remain valid for the lifetime of this object.
     */
    explicit IirBiquad(const float32_t *coeffs) : coeffs_(coeffs)
    {
        reset();
        arm_biquad_cascade_df1_init_f32(&inst_, N_STAGES, coeffs_, state_);
    }

    IirBiquad(const IirBiquad &)            = delete;
    IirBiquad &operator=(const IirBiquad &) = delete;

    /**
     * @brief Process one block of samples in-place or out-of-place.
     * @param p_src      Input buffer  (length >= block_size).
     * @param p_dst      Output buffer (length >= block_size; may equal p_src).
     * @param block_size Samples to process.
     */
    void process(const float32_t *p_src, float32_t *p_dst, uint32_t block_size)
    {
        arm_biquad_cascade_df1_f32(&inst_, p_src, p_dst, block_size);
    }

    /** @brief Zero internal delay-line state. */
    void reset()
    {
        std::memset(state_, 0, sizeof(state_));
    }

    /** @brief Return the number of biquad stages. */
    static constexpr uint8_t  numStages() { return N_STAGES; }
    /** @brief Return the configured block size. */
    static constexpr uint32_t blockSize() { return BLOCK_SIZE; }

private:
    arm_biquad_casd_df1_inst_f32 inst_{};
    const float32_t *const coeffs_;
    float32_t state_[N_STAGES * 4U]{};
};


/* ── Concrete specialisations ────────────────────────────────────────────── */

static constexpr uint32_t IIR_BLOCK_SIZE_CPP = 64U;

/**
 * @brief Butterworth IIR lowpass, fc=100 Hz, fs=1000 Hz, order 4 (2 stages).
 */
class IirLowpass100Hz : public IirBiquad<2U, IIR_BLOCK_SIZE_CPP> {
public:
    IirLowpass100Hz();
};

/**
 * @brief Butterworth IIR highpass, fc=200 Hz, fs=8000 Hz, order 4 (2 stages).
 */
class IirHighpass200Hz : public IirBiquad<2U, IIR_BLOCK_SIZE_CPP> {
public:
    IirHighpass200Hz();
};

/**
 * @brief Butterworth IIR bandpass, 20-300 Hz, fs=2000 Hz, order 6 (3 stages).
 */
class IirBandpass20_300 : public IirBiquad<3U, IIR_BLOCK_SIZE_CPP> {
public:
    IirBandpass20_300();
};

#endif /* IIR_BIQUAD_HPP */
