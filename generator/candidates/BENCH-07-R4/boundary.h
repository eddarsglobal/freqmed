/* SPDX-License-Identifier: Apache-2.0 */
#ifndef FM_BENCH07_R4_BOUNDARY_H
#define FM_BENCH07_R4_BOUNDARY_H
#include <stdatomic.h>
typedef struct { atomic_uint state; } FMCallbackBoundary;
/* Four distinct slots: input, output, control producer, control consumer.
 * One owner per slot. Context must outlive all attempted entries, even refused
 * ones. Init once before publication; leave only after successful entry. */
int fm_boundary_init(FMCallbackBoundary *b);
int fm_boundary_enter(FMCallbackBoundary *b,unsigned slot);
void fm_boundary_leave(FMCallbackBoundary *b,unsigned slot);
void fm_boundary_close(FMCallbackBoundary *b);
unsigned fm_boundary_active(const FMCallbackBoundary *b);
int fm_boundary_closed(const FMCallbackBoundary *b);
int fm_boundary_quiescent(const FMCallbackBoundary *b);
/* Facts from control owner, not independently verified or authorization. */
int fm_boundary_releasable(const FMCallbackBoundary *b,int detached,int joined);
#endif
