/**
 * @file  DcRemover.cpp
 * @brief DC remover concrete specialisation — coefficient storage.
 *
 * R = exp(-2*pi * fc / fs) = exp(-2*pi * 10 / 1000) ≈ 0.9391013674
 *
 * CMSIS DF1 coefficient array (1 stage):
 *   {b0=1, b1=-1, b2=0, a1_cmsis=+R, a2_cmsis=0}
 */

/* Coefficients are in DcRemover_coeffs.hpp (AUTO-GENERATED — regen with ftb embed). */
#include "DcRemover_coeffs.hpp"
#include "DcRemover.hpp"

DcRemover10Hz::DcRemover10Hz()
    : DcRemover(k_dc_rem10_coeffs)
{}
