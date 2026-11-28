/* SPDX-License-Identifier: Apache-2.0 */
/* Native descriptors and private buffers only; no audio stream or registration. */
#define _POSIX_C_SOURCE 200809L
#include "runtime.h"
#include "mac_profile.h"
#include "session_clock.h"
#include "mac_capture_pinned.inc"
#define CHECK(x) do{if(!(x)){fprintf(stderr,"BENCH07_R2_CHECK_FAILED line=%d\n",__LINE__);goto done;}checks++;}while(0)
static int bound(const FMNative7Pair *p,const FMReadinessProfile *r){
    AudioDeviceID id=0;
    return default_id(&id)&&id==p->out.device&&r->endpoint.rate==p->out.logical.rate&&
        r->endpoint.channels==p->out.logical.channels&&r->buffer_frames==p->out.logical.frames&&
        !p->in.running&&!p->out.running&&p->in.opposite_streams==0&&p->out.opposite_streams==0;
}
static int refresh(const FMNative7Pair *p,FMReadinessProfile *r){
    FMNative7Pair fresh={0};
    return fm_native7_capture(&fresh)&&fm_native7_pair_equal(p,&fresh)&&capture(r)&&bound(p,r);
}
static int zero(const float *p,size_t n){for(size_t i=0;i<n;i++)if(p[i]!=0.0f)return 0;return 1;}
static int stereo(const float *p,size_t frames,size_t channels){
    for(size_t i=0;i<frames;i++){
        if(!isfinite(p[i*channels])||fabsf(p[i*channels])>0.25f)return 0;
        for(size_t c=1;c<channels;c++)if(p[i*channels+c]!=p[i*channels])return 0;
    }return 1;
}
int main(void){
    FMNative7Pair p={0},q={0};FMReadinessProfile a={0},b={0},fresh={0};
    FMPrivateRuntime *r=NULL;float *out=NULL,*src=NULL,*dst=NULL;
    FMPrivateReceipt nominal={0},partial={0};
    uint64_t now=0,t=0;size_t iv=0,ov=0,written=0;unsigned checks=0;int ok=0;
    FMCommand command={FM_ACOUSTIC,1000.0,0.25,1000U};
    CHECK(fm_native7_capture(&p)&&capture(&a)&&bound(&p,&a));
    CHECK(fm_native7_capture(&q)&&capture(&b)&&bound(&q,&b));
    CHECK(fm_native7_pair_equal(&p,&q)&&fm_native7_layout_ready(&q)&&fm_readiness_assess(&a,&b)==FM_RD_METADATA_ONLY);
    CHECK(q.out.logical.rate>2000&&q.out.logical.rate/1000<q.out.logical.frames);
    iv=(size_t)q.in.logical.frames*q.in.logical.channels;
    ov=(size_t)q.out.logical.frames*q.out.logical.channels;
    out=calloc(ov,sizeof(float));src=calloc(iv,sizeof(float));dst=calloc(iv,sizeof(float));
    CHECK(out&&src&&dst);
    /* Numerical structural vectors, not observations or acoustic measurements. */
    for(size_t i=0;i<iv;i++)src[i]=(i%2)?-0.125f:0.25f;
    CHECK(fm_session_clock_ms(&now));
    r=fm_private_create(&a,&b,&q.in.logical,&q.out.logical,&command,now);
    CHECK(r);
    for(uint64_t seq=0;seq<2;seq++){
        CHECK(refresh(&q,&fresh)&&fm_session_clock_ms(&t));
        CHECK(fm_private_generate(r,&fresh,t,seq,out,ov,&written)==FM_RT_BLOCK&&written==q.out.logical.frames);
        CHECK(stereo(out,written,q.out.logical.channels)&&!zero(out,ov));
        CHECK(fm_private_accept(r,t,seq,src,iv,dst,iv)&&memcmp(src,dst,iv*sizeof(float))==0);
    }
    fm_private_stop(r,FM_R3_STOP);nominal=fm_private_receipt(r);
    CHECK(nominal.closed&&nominal.guardian_off&&nominal.reasons==FM_R3_STOP);
    CHECK(nominal.output_blocks==2&&nominal.input_blocks==2&&nominal.padding_frames==0);
    CHECK(fm_private_generate(r,&fresh,t,2,out,ov,&written)==FM_RT_REFUSED&&!written&&zero(out,ov));
    CHECK(!fm_private_accept(r,t,2,src,iv,dst,iv)&&zero(dst,iv));
    fm_private_destroy(r);r=NULL;
    /* Deterministic boundary clock arguments: software contract only. */
    CHECK(fm_session_clock_ms(&now));
    r=fm_private_create(&a,&b,&q.in.logical,&q.out.logical,&command,now);
    CHECK(r);
    CHECK(fm_private_generate(r,&b,now,1,out,ov,&written)==FM_RT_REFUSED&&zero(out,ov));
    CHECK(fm_private_receipt(r).closed&&fm_private_receipt(r).reasons==FM_R3_FAULT);
    fm_private_destroy(r);r=NULL;
    r=fm_private_create(&a,&b,&q.in.logical,&q.out.logical,&command,now);
    CHECK(r);
    CHECK(!fm_private_accept(r,now,1,src,iv,dst,iv)&&zero(dst,iv));
    CHECK(fm_private_receipt(r).closed&&fm_private_receipt(r).reasons==FM_R3_FAULT);
    fm_private_destroy(r);r=NULL;
    r=fm_private_create(&a,&b,&q.in.logical,&q.out.logical,&command,now);
    CHECK(r);
    CHECK(fm_private_generate(r,&b,now+1000,0,out,ov,&written)==FM_RT_REFUSED&&zero(out,ov));
    CHECK(fm_private_receipt(r).closed&&fm_private_receipt(r).reasons==FM_R3_TIMEOUT);
    fm_private_destroy(r);r=NULL;
    r=fm_private_create(&a,&b,&q.in.logical,&q.out.logical,&command,now);
    CHECK(r&&now>0);
    CHECK(!fm_private_accept(r,now-1,0,src,iv,dst,iv)&&zero(dst,iv));
    CHECK(fm_private_receipt(r).closed&&fm_private_receipt(r).reasons==FM_R3_CLOCK);
    fm_private_destroy(r);r=NULL;
    r=fm_private_create(&a,&b,&q.in.logical,&q.out.logical,&command,now);
    CHECK(r);
    fm_private_stop(r,FM_R3_CHANGE);
    CHECK(fm_private_generate(r,&b,now,0,out,ov,&written)==FM_RT_REFUSED&&zero(out,ov));
    CHECK(fm_private_receipt(r).closed&&fm_private_receipt(r).reasons==FM_R3_CHANGE);
    fm_private_destroy(r);r=NULL;
    command.duration_ms=1;
    r=fm_private_create(&a,&b,&q.in.logical,&q.out.logical,&command,now);
    CHECK(r);
    CHECK(fm_private_generate(r,&b,now,0,out,ov,&written)==FM_RT_DONE);
    partial=fm_private_receipt(r);
    CHECK(written==(uint64_t)q.out.logical.rate/1000&&written>0&&written<q.out.logical.frames);
    CHECK(zero(out+written*q.out.logical.channels,ov-written*q.out.logical.channels));
    CHECK(partial.closed&&partial.guardian_off&&partial.output_frames==written&&partial.padding_frames==q.out.logical.frames-written);
    CHECK(refresh(&q,&fresh)&&!fm_duplex_physical_allowed()&&!fm_acoustic_native_backend_available());
    ok=1;
done:
    fm_private_destroy(r);free(out);free(src);free(dst);
    printf("{\"status\":\"%s\",\"checks\":%u,\"output_frames\":%llu,\"output_blocks\":%llu,"
        "\"private_input_vector_frames\":%llu,\"private_input_vector_blocks\":%llu,"
        "\"partial_frames\":%llu,\"partial_padding_frames\":%llu,\"guardian_off\":%s,"
        "\"resources_closed\":%s,\"input_samples_acquired\":0,\"output_samples_emitted\":0,"
        "\"stream_opened\":false,\"physical_admission\":\"HARD_DENIED\"}\n",
        ok?"PASS_PRIVATE_RUNTIME":"BLOCK",checks,(unsigned long long)nominal.output_frames,
        (unsigned long long)nominal.output_blocks,(unsigned long long)nominal.input_frames,
        (unsigned long long)nominal.input_blocks,(unsigned long long)partial.output_frames,
        (unsigned long long)partial.padding_frames,nominal.guardian_off&&partial.guardian_off?"true":"false",
        nominal.closed&&partial.closed?"true":"false");
    return ok?0:75;
}
