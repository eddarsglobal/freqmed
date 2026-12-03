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
