/**
 * @file  DcRemover.hpp
 * @brief DC remover (first-order IIR highpass) C++ wrapper — ARM Cortex-M3/M4/M33
 *
 * Transfer function:
 *   H(z) = (1 - z^-1) / (1 - R·z^-1)
 *   R = exp(-2π·fc/fs)
 *
 * Default parameters (DcRemover10Hz):
 *   fc = 10 Hz,  fs = 1000 Hz,  R ≈ 0.9391
 *
 * Realised as a single CMSIS biquad DF1 stage:
 *   CMSIS coefficients: {b0=1, b1=-1, b2=0, a1_cmsis=+R, a2_cmsis=0}
 *
 * Use DcRemover as a pre-stage before any frequency-selective filter to remove
 * ADC offset drift without disturbing the passband.
 */

#ifndef DC_REMOVER_HPP
#define DC_REMOVER_HPP

#include <cstdint>
#include <cstring>
#include "arm_math.h"
#include "IirBiquad.hpp"

/**
 * @brief DC remover with configurable fc/fs via template-selected coefficients.
 *
 * For most applications, use the concrete DcRemover10Hz specialisation below.
 * To create a version with different fc/fs, supply a pointer to a 5-element
 * CMSIS coefficient array: {1.0f, -1.0f, 0.0f, R, 0.0f}.
 */
static constexpr uint32_t DC_REM_BLOCK_SIZE_CPP = 64U;

class DcRemover : public IirBiquad<1U, DC_REM_BLOCK_SIZE_CPP> {
public:
    /**
     * @brief Construct DC remover with custom coefficients.
     * @param coeffs  5-element CMSIS coefficient array: {1,-1,0,R,0}.
     *                Pointer must remain valid for the object's lifetime.
     */
    explicit DcRemover(const float32_t *coeffs)
        : IirBiquad<1U, DC_REM_BLOCK_SIZE_CPP>(coeffs) {}
};

/**
 * @brief DC remover, fc=10 Hz, fs=1000 Hz, R≈0.9391.
 *
 * The coefficient array is defined in DcRemover.cpp.
 */
class DcRemover10Hz : public DcRemover {
public:
    DcRemover10Hz();
};

#endif /* DC_REMOVER_HPP */
