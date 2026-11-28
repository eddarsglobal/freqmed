/* SPDX-License-Identifier: Apache-2.0 */
#ifndef FM_BENCH07_R2_RUNTIME_H
#define FM_BENCH07_R2_RUNTIME_H
#include "digital_signal.h"
#include "duplex.h"
#include "interlock.h"
typedef struct FMPrivateRuntime FMPrivateRuntime;
typedef enum { FM_RT_BLOCK=0, FM_RT_DONE, FM_RT_REFUSED } FMPrivateResult;
typedef struct { uint64_t output_frames,output_blocks,input_frames,input_blocks,padding_frames; unsigned reasons; int closed,guardian_off; } FMPrivateReceipt;
/* Private RAM only. One owner of all operations including destruction.
 * now is monotonic milliseconds, no clock or device activation in this API. */
FMPrivateRuntime *fm_private_create(const FMReadinessProfile *a,const FMReadinessProfile *b,
    const FMOutputSpec *in,const FMOutputSpec *out,const FMCommand *cmd,uint64_t now);
FMPrivateResult fm_private_generate(FMPrivateRuntime *r,const FMReadinessProfile *fresh,
    uint64_t now,uint64_t sequence,float *dst,size_t values,size_t *written);
int fm_private_accept(FMPrivateRuntime *r,uint64_t now,uint64_t sequence,
    const float *src,size_t values,float *dst,size_t capacity);
void fm_private_stop(FMPrivateRuntime *r,unsigned reason);
FMPrivateReceipt fm_private_receipt(const FMPrivateRuntime *r);
void fm_private_destroy(FMPrivateRuntime *r);
#endif
