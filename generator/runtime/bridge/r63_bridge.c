/* SPDX-License-Identifier: Apache-2.0 */
#include "r63_bridge.h"
#include "runtime.h"
int fm_r63_missing_profile_refused(void) {
    FMPrivateRuntime *r=fm_private_create(0,0,0,0,0,0);
    if(r) { fm_private_destroy(r); return 0; }
    FMPrivateReceipt receipt=fm_private_receipt(0);
    fm_private_stop(0,FM_R3_STOP);
    fm_private_destroy(0);
    return receipt.output_frames==0 && receipt.input_frames==0 &&
           receipt.output_blocks==0 && receipt.input_blocks==0;
}

uint32_t fm_r64_admission_checks(void) {
    uint32_t mask=0;
    FMPrivateRuntime *r=fm_private_create(0,0,0,0,0,0);
    if (!r) mask|=1u;
    else { fm_private_destroy(r); return mask; }
    FMPrivateReceipt receipt=fm_private_receipt(0);
    if (!receipt.output_frames && !receipt.output_blocks &&
        !receipt.input_frames && !receipt.input_blocks && !receipt.padding_frames) mask|=2u;
    if (fm_r61_acoustic_physical_allowed()==0) mask|=4u;
    if (fm_r61_em_contract_status()==-1) mask|=8u;
    return mask;
}
