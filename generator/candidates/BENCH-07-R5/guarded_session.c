/* SPDX-License-Identifier: Apache-2.0 */
#include "guarded_session.h"
typedef struct {
    FMCallbackBoundary gate;
    FMLaneWork lane;
    FMOwnerWork owner;
    void *ctx;
} FMGuarded;
static int guarded_lane(void *ctx,unsigned lane,unsigned phase,uint64_t seq){
    FMGuarded *g=ctx;
    if(lane>1||!fm_boundary_enter(&g->gate,lane)){
        fm_boundary_close(&g->gate);return 0;
    }
    int ok=g->lane(g->ctx,lane,phase,seq);
    if(!ok)fm_boundary_close(&g->gate);
    fm_boundary_leave(&g->gate,lane);
    return ok&&!fm_boundary_closed(&g->gate);
}
static int guarded_owner(void *ctx,uint64_t seq){
    FMGuarded *g=ctx;
    if(!fm_boundary_enter(&g->gate,2)){fm_boundary_close(&g->gate);return 0;}
    if(!fm_boundary_enter(&g->gate,3)){
        fm_boundary_close(&g->gate);fm_boundary_leave(&g->gate,2);return 0;
    }
    int ok=g->owner(g->ctx,seq);
    if(!ok)fm_boundary_close(&g->gate);
    fm_boundary_leave(&g->gate,3);fm_boundary_leave(&g->gate,2);
    return ok&&!fm_boundary_closed(&g->gate);
}
FMGuardedReceipt fm_guarded_run(uint64_t rounds,FMLaneWork lane,FMOwnerWork owner,void *ctx){
    FMGuardedReceipt r={0};r.schedule.failed=1;
    if(!lane||!owner)return r;
    FMGuarded g={0};g.lane=lane;g.owner=owner;g.ctx=ctx;
    if(!fm_boundary_init(&g.gate))return r;
    r.schedule=fm_schedule_run(rounds,guarded_lane,guarded_owner,&g);
    fm_boundary_close(&g.gate);
    r.active_after_join=fm_boundary_active(&g.gate);
    r.closed=fm_boundary_closed(&g.gate);
    r.quiescent=fm_boundary_quiescent(&g.gate);
    /* No OS callbacks are registered by this function. Scheduler returns only
     * after joining every created private worker, or terminates the process. */
    r.releasable=fm_boundary_releasable(&g.gate,1,r.schedule.started==r.schedule.joined);
    return r;
}
