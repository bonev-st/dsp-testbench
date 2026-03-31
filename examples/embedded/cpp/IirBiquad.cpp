/* Coefficients are in IirBiquad_coeffs.hpp (AUTO-GENERATED — regen with ftb embed). */
#include "IirBiquad_coeffs.hpp"
#include "IirBiquad.hpp"

IirLowpass100Hz::IirLowpass100Hz()
    : IirBiquad<2U, IIR_BLOCK_SIZE_CPP>(k_iir_lp100_coeffs)
{}

IirHighpass200Hz::IirHighpass200Hz()
    : IirBiquad<2U, IIR_BLOCK_SIZE_CPP>(k_iir_hp200_coeffs)
{}

IirBandpass20_300::IirBandpass20_300()
    : IirBiquad<3U, IIR_BLOCK_SIZE_CPP>(k_iir_bp20_300_coeffs)
{}
