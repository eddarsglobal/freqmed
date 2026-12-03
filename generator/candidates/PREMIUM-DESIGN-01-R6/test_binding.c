/* SPDX-License-Identifier: Apache-2.0 */
#include "binding.h"
#include "em_device_contract.h"
#include <stdio.h>
int main(void) {
    if (fm_r61_acoustic_physical_allowed()!=0) return 1;
    if (fm_r61_em_contract_status()!=FM_EM_BAD_ARGUMENT) return 2;
    puts("R61_NATIVE_POLICY_BINDING=2/2_PASS");
    puts("PHYSICAL_ADMISSION=HARD_DENIED");
    return 0;
}
