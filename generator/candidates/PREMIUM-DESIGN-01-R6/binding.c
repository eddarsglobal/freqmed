/* SPDX-License-Identifier: Apache-2.0 */
#include "binding.h"
#include "interlock.h"
#include "em_device_contract.h"
int fm_r61_acoustic_physical_allowed(void) {
    return fm_interlock_physical_allowed(0);
}
int fm_r61_em_contract_status(void) {
    return (int)fm_em_check_contract_shape(0,0,0);
}
