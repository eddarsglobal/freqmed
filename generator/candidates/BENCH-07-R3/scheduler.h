/* SPDX-License-Identifier: Apache-2.0 */
#ifndef FM_BENCH07_R3_SCHEDULER_H
#define FM_BENCH07_R3_SCHEDULER_H
#include <stdint.h>
typedef int (*FMLaneWork)(void *ctx,unsigned lane,unsigned phase,uint64_t seq);
typedef int (*FMOwnerWork)(void *ctx,uint64_t seq);
typedef struct { uint64_t rounds; unsigned started,joined; int failed; } FMScheduleReceipt;
/* Two POSIX workers prepare (phase 0) and consume (phase 1) private blocks.
 * Owner dispatch runs only on caller thread, between those phases.
 * Callbacks must finish, use disjoint lane buffers, and not reenter scheduler.
 * No hard RT deadline, hardware callback or external cancellation. */
FMScheduleReceipt fm_schedule_run(uint64_t rounds,FMLaneWork lane,FMOwnerWork owner,void *ctx);
#endif
