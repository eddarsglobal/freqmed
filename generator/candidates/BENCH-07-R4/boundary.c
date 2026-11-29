/* SPDX-License-Identifier: Apache-2.0 */
#include "boundary.h"
#define FM_B_CLOSED 16U
#define FM_B_ACTIVE 15U
int fm_boundary_init(FMCallbackBoundary *b){
    if(!b)return 0;
    atomic_init(&b->state,0U);
    if(!atomic_is_lock_free(&b->state)){atomic_store(&b->state,FM_B_CLOSED);return 0;}
    return 1;
}
int fm_boundary_enter(FMCallbackBoundary *b,unsigned slot){
    if(!b||slot>=4)return 0;
    unsigned bit=1U<<slot;
    unsigned old=atomic_load_explicit(&b->state,memory_order_acquire);
    /* Bounded attempts: no waiting for another owner. Refuse contention. */
    for(unsigned i=0;i<4;i++){
        if(old&(FM_B_CLOSED|bit))return 0;
        if(atomic_compare_exchange_strong_explicit(&b->state,&old,old|bit,
            memory_order_acq_rel,memory_order_acquire))return 1;
    }
    return 0;
}
void fm_boundary_leave(FMCallbackBoundary *b,unsigned slot){
    if(b&&slot<4)atomic_fetch_and_explicit(&b->state,~(1U<<slot),memory_order_acq_rel);
}
void fm_boundary_close(FMCallbackBoundary *b){
    if(b)atomic_fetch_or_explicit(&b->state,FM_B_CLOSED,memory_order_acq_rel);
}
unsigned fm_boundary_active(const FMCallbackBoundary *b){
    return b?atomic_load_explicit(&b->state,memory_order_acquire)&FM_B_ACTIVE:0;
}
int fm_boundary_closed(const FMCallbackBoundary *b){
    return b&&(atomic_load_explicit(&b->state,memory_order_acquire)&FM_B_CLOSED)!=0;
}
int fm_boundary_quiescent(const FMCallbackBoundary *b){
    return b&&atomic_load_explicit(&b->state,memory_order_acquire)==FM_B_CLOSED;
}
int fm_boundary_releasable(const FMCallbackBoundary *b,int detached,int joined){
    return detached==1&&joined==1&&fm_boundary_quiescent(b);
}
