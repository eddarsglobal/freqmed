/* SPDX-License-Identifier: Apache-2.0 */
#ifndef FM_R63_BRIDGE_H
#define FM_R63_BRIDGE_H
#include <stdint.h>
int fm_r61_acoustic_physical_allowed(void);
int fm_r61_em_contract_status(void);
/* Negative admission probe only; never manufactures hardware metadata. */
int fm_r63_missing_profile_refused(void);
#endif
