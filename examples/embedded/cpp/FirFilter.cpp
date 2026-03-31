/**
 * @file  FirFilter.cpp
 * @brief Concrete FIR filter specialisations — coefficient storage.
 *
 * Only the coefficient array and constructor body live here;
 * the template logic is in FirFilter.hpp.
 */

/* Coefficients are in FirFilter_coeffs.hpp (AUTO-GENERATED — regen with ftb embed). */
#include "FirFilter_coeffs.hpp"
#include "FirFilter.hpp"

FirLowpass100Hz::FirLowpass100Hz()
    : FirFilter<FIR_LP_NUM_TAPS_CPP, FIR_LP_BLOCK_SIZE_CPP>(k_fir_lp100_coeffs)
{}
