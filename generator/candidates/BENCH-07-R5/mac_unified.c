/* SPDX-License-Identifier: Apache-2.0 */
/* Guarded private workers, live read-only HAL descriptors; no physical I/O. */
#define _POSIX_C_SOURCE 200809L
#include "guarded_session.h"
#include "runtime_mac_prefix.inc"
#include <pthread.h>
typedef struct {
    FMPrivateRuntime *r;const FMNative7Pair *pair;
    float *out,*src,*dst;size_t iv,ov;
    uint64_t begin,seen[2];pthread_t owner;unsigned mode;
} Work;
static int lane_work(void *arg,unsigned lane,unsigned phase,uint64_t seq){
    Work *w=arg;
    if(pthread_equal(pthread_self(),w->owner)||w->seen[lane]!=seq)return 0;
    if(!phase){
        if(w->mode==1&&lane==1&&seq==3)return 0;
        if(lane==0)for(size_t i=0;i<w->ov;i++)w->out[i]=-2.0f;
        else for(size_t i=0;i<w->iv;i++)w->src[i]=((i+seq)%2)?-0.125f:0.25f;
        return 1;
    }
    int ok=lane==0?stereo(w->out,w->pair->out.logical.frames,w->pair->out.logical.channels)&&!zero(w->out,w->ov):
        memcmp(w->src,w->dst,w->iv*sizeof(float))==0;
    if(ok)w->seen[lane]++;
    return ok;
}
static int dispatch(void *arg,uint64_t seq){
    Work *w=arg;FMReadinessProfile fresh={0};uint64_t now=0;size_t n=0;
    if(!pthread_equal(pthread_self(),w->owner)||!refresh(w->pair,&fresh)){
        fm_private_stop(w->r,FM_R3_CHANGE);return 0;
    }
    if(!fm_session_clock_ms(&now)){fm_private_stop(w->r,FM_R3_CLOCK);return 0;}
    /* Explicit software deadline boundary, not an observed hardware delay. */
    if(w->mode==2&&seq==3)now=w->begin+3000;
    return fm_private_generate(w->r,&fresh,now,seq,w->out,w->ov,&n)==FM_RT_BLOCK&&
        n==w->pair->out.logical.frames&&fm_private_accept(w->r,now,seq,w->src,w->iv,w->dst,w->iv);
}
static int scenario(Work *w,const FMReadinessProfile *a,const FMReadinessProfile *b,unsigned mode,
                    FMGuardedReceipt *g,FMPrivateReceipt *r){
    FMCommand cmd={FM_ACOUSTIC,1000.0,0.25,3000U};
    w->mode=mode;w->seen[0]=w->seen[1]=0;
    if(!fm_session_clock_ms(&w->begin))return 0;
    w->r=fm_private_create(a,b,&w->pair->in.logical,&w->pair->out.logical,&cmd,w->begin);
    if(!w->r)return 0;
    *g=fm_guarded_run(8,lane_work,dispatch,w);
    FMScheduleReceipt *s=&g->schedule;
    if(!g->closed||!g->quiescent||!g->releasable||g->active_after_join)abort();
    /* Return from scheduler proves both created workers joined or process aborted.
       Only the owner touches runtime internals. An earlier owner-side refusal may
       already have closed them; worker buffers remain live until both joins. */
    FMPrivateReceipt before=fm_private_receipt(w->r);
    if(!before.closed)fm_private_stop(w->r,s->failed?FM_R3_FAULT:FM_R3_STOP);
    *r=fm_private_receipt(w->r);
    fm_private_destroy(w->r);w->r=NULL;
    uint64_t expected=mode?3:8;
    unsigned reason=mode==2?FM_R3_TIMEOUT:mode==1?FM_R3_FAULT:FM_R3_STOP;
    return s->started==2&&s->joined==2&&s->rounds==expected&&s->failed==(mode!=0)&&
        w->seen[0]==expected&&w->seen[1]==expected&&r->closed&&r->guardian_off&&r->reasons==reason&&
        r->output_blocks==expected&&r->input_blocks==expected&&
        r->output_frames==expected*w->pair->out.logical.frames&&r->input_frames==expected*w->pair->in.logical.frames&&
        r->padding_frames==0;
}
int main(void){
    FMNative7Pair p={0},q={0};FMReadinessProfile a={0},b={0},fresh={0};Work w={0};
    FMGuardedReceipt g[3]={0};FMPrivateReceipt r[3]={{0}};unsigned passed=0;int ok=0;
    if(!fm_native7_capture(&p)||!capture(&a)||!bound(&p,&a)||
       !fm_native7_capture(&q)||!capture(&b)||!bound(&q,&b)||
       !fm_native7_pair_equal(&p,&q)||!fm_native7_layout_ready(&q)||
       fm_readiness_assess(&a,&b)!=FM_RD_METADATA_ONLY||
       q.out.logical.rate<=2000||8.0*q.out.logical.frames>=3.0*q.out.logical.rate)goto done;
    w.pair=&q;w.owner=pthread_self();
    w.iv=(size_t)q.in.logical.frames*q.in.logical.channels;w.ov=(size_t)q.out.logical.frames*q.out.logical.channels;
    w.src=calloc(w.iv,sizeof(float));w.dst=calloc(w.iv,sizeof(float));w.out=calloc(w.ov,sizeof(float));
    if(!w.src||!w.dst||!w.out)goto done;
    for(unsigned i=0;i<3;i++){if(!scenario(&w,&a,&b,i,&g[i],&r[i]))goto done;passed++;}
    ok=refresh(&q,&fresh)&&!fm_duplex_physical_allowed()&&!fm_acoustic_native_backend_available();
done:
    free(w.src);free(w.dst);free(w.out);
    printf("{\"status\":\"%s\",\"scenarios_passed\":%u,\"nominal_rounds\":%llu,"
        "\"worker_failure_rounds\":%llu,\"deadline_failure_rounds\":%llu,"
        "\"workers_started\":%u,\"workers_joined\":%u,\"guarded_sessions\":%u,\"active_after_join\":%u,\"nominal_output_frames\":%llu,"
        "\"nominal_private_input_frames\":%llu,\"worker_failure_reason\":%u,\"deadline_reason\":%u,"
        "\"resources_closed\":%s,\"guardian_off\":%s,\"stream_opened\":false,"
        "\"input_samples_acquired\":0,\"output_samples_emitted\":0,\"physical_admission\":\"HARD_DENIED\"}\n",
        ok?"PASS_UNIFIED_PRIVATE_BACKEND":"BLOCK",passed,(unsigned long long)g[0].schedule.rounds,
        (unsigned long long)g[1].schedule.rounds,(unsigned long long)g[2].schedule.rounds,
        g[0].schedule.started+g[1].schedule.started+g[2].schedule.started,
        g[0].schedule.joined+g[1].schedule.joined+g[2].schedule.joined,
        (unsigned)(g[0].releasable+g[1].releasable+g[2].releasable),
        g[0].active_after_join|g[1].active_after_join|g[2].active_after_join,
        (unsigned long long)r[0].output_frames,(unsigned long long)r[0].input_frames,r[1].reasons,r[2].reasons,
        r[0].closed&&r[1].closed&&r[2].closed?"true":"false",
        r[0].guardian_off&&r[1].guardian_off&&r[2].guardian_off?"true":"false");
    return ok?0:75;
}
