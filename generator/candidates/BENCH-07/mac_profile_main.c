/* SPDX-License-Identifier: Apache-2.0 */
#include "mac_profile.h"
#include <stdio.h>
int main(void){
    FMNative7Pair a={0},b={0};
    if(!fm_native7_capture(&a)||!fm_native7_capture(&b)||!fm_native7_pair_equal(&a,&b)||
       !fm_native7_layout_ready(&b)){
        puts("{\"status\":\"BLOCK_PROFILE\"}");return 75;
    }
    FMDuplex *d=fm_duplex_create(&b.in.logical,&b.out.logical);
    if(!d){puts("{\"status\":\"BLOCK_PRIVATE_ALLOCATION\"}");return 75;}
    int denied=!fm_duplex_physical_allowed();
    fm_duplex_stop(d);int stopped=fm_duplex_stopped(d);fm_duplex_destroy(d);
    printf("{\"status\":\"%s\",\"input_rate_hz\":%.17g,\"output_rate_hz\":%.17g,"
        "\"input_frames\":%u,\"output_frames\":%u,\"input_channels\":%u,\"output_channels\":%u,"
        "\"input_opposite_streams\":%d,\"output_opposite_streams\":%d,\"input_running\":%u,\"output_running\":%u,"
        "\"layout_stable\":true,\"private_resources_stopped\":%s,\"physical_admission\":\"HARD_DENIED\","
        "\"input_samples_acquired\":0,\"output_samples_emitted\":0,\"stream_opened\":false}\n",
        denied&&stopped?"PASS_NATIVE_DUPLEX_PROFILE":"BLOCK",
        b.in.logical.rate,b.out.logical.rate,(unsigned)b.in.logical.frames,(unsigned)b.out.logical.frames,
        (unsigned)b.in.logical.channels,(unsigned)b.out.logical.channels,b.in.opposite_streams,b.out.opposite_streams,
        (unsigned)b.in.running,(unsigned)b.out.running,stopped?"true":"false");
    return denied&&stopped?0:75;
}
