/* SPDX-License-Identifier: Apache-2.0 */
#include "guarded_session.h"
#include <pthread.h>
#include <stdio.h>
#define C(x) do{if(!(x)){fprintf(stderr,"FAIL line %d\n",__LINE__);return 1;}n++;}while(0)
typedef struct { pthread_t caller;uint64_t prep[2],done[2],owner;unsigned mode; } T;
static int lane(void *ctx,unsigned i,unsigned phase,uint64_t seq){
    T *t=ctx;
    if(pthread_equal(t->caller,pthread_self()))return 0;
    if(!phase){
        if(t->prep[i]!=seq)return 0;
        if(t->mode==1&&i==1&&seq==2)return 0;
        t->prep[i]++;return 1;
    }
    if(t->done[i]!=seq)return 0;
    if(t->mode==3&&i==0&&seq==2)return 0;
    t->done[i]++;return 1;
}
static int owner(void *ctx,uint64_t seq){
    T *t=ctx;
    if(!pthread_equal(t->caller,pthread_self())||t->owner!=seq||
       t->prep[0]!=seq+1||t->prep[1]!=seq+1||
       t->done[0]!=seq||t->done[1]!=seq)return 0;
    if(t->mode==2&&seq==2)return 0;
    t->owner++;return 1;
}
int main(void){
    unsigned n=0;T t={0};t.caller=pthread_self();
    FMGuardedReceipt r=fm_guarded_run(1,NULL,owner,&t);
    C(r.schedule.failed&&!r.releasable);
    r=fm_guarded_run(0,lane,owner,&t);
    C(r.schedule.failed&&r.schedule.started==0&&r.releasable);
    for(unsigned mode=0;mode<4;mode++){
        t=(T){0};t.caller=pthread_self();t.mode=mode;
        r=fm_guarded_run(64,lane,owner,&t);
        C(r.schedule.started==2&&r.schedule.joined==2);
        C(r.schedule.rounds==(mode?2U:64U));
        C(r.schedule.failed==(mode!=0));
        C(r.closed&&r.quiescent&&r.releasable&&r.active_after_join==0);
        C(t.owner==(mode==3?3U:mode?2U:64U));
    }
    printf("BENCH07_R5_GUARDED_ASSERTIONS=%u PASS\n",n);return 0;
}
