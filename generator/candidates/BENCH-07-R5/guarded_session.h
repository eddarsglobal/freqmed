/* SPDX-License-Identifier: Apache-2.0 */
#ifndef FM_BENCH07_R5_GUARDED_SESSION_H
#define FM_BENCH07_R5_GUARDED_SESSION_H
#include "scheduler.h"
#include "boundary.h"
typedef struct {
    FMScheduleReceipt schedule;
    unsigned active_after_join;
    int closed,quiescent,releasable;
} FMGuardedReceipt;
/* Private software workers only. No CoreAudio IOProc or hardware admission.
 * Caller owns context throughout; callbacks must finish and not escape it. */
FMGuardedReceipt fm_guarded_run(uint64_t rounds,FMLaneWork lane,FMOwnerWork owner,void *ctx);
#endif
