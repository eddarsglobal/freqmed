/* SPDX-License-Identifier: Apache-2.0 */
#include "runtime.h"
#include <stdlib.h>
#include <string.h>
struct FMPrivateRuntime {
    FMDigital digital;
    FMInterlock gate;
    FMDuplex *path;
    FMOutputSpec in,out;
    double *mono;
    uint64_t token;
    FMPrivateReceipt receipt;
};
static int guardian_off(const FMPrivateRuntime *r){
    return r->digital.assembly.state==FM_A_OFF&&!r->digital.assembly.recovery.binding.token&&
        r->digital.assembly.guardian.state==FM_OFF&&!r->digital.assembly.guardian.physical_output_enabled&&
        !fm_acoustic_native_backend_available()&&!fm_duplex_physical_allowed();
}
void fm_private_stop(FMPrivateRuntime *r,unsigned reason){
    if(!r)return;
    fm_interlock_trip(&r->gate,reason?reason:FM_R3_FAULT);
    if(r->receipt.closed)return;
    fm_duplex_stop(r->path);
    if(r->digital.assembly.recovery.binding.token&&fm_digital_stop(&r->digital,r->token)!=FM_D_OK)
        fm_interlock_trip(&r->gate,FM_R3_FAULT);
    fm_duplex_destroy(r->path);r->path=NULL;
    free(r->mono);r->mono=NULL;
    r->receipt.closed=1;
}
FMPrivateReceipt fm_private_receipt(const FMPrivateRuntime *r){
    FMPrivateReceipt result={0};
    if(r){result=r->receipt;result.reasons=fm_interlock_reasons(&r->gate);result.guardian_off=guardian_off(r);}
    return result;
}
void fm_private_destroy(FMPrivateRuntime *r){if(r){fm_private_stop(r,FM_R3_STOP);free(r);}}
FMPrivateRuntime *fm_private_create(const FMReadinessProfile *a,const FMReadinessProfile *b,
    const FMOutputSpec *in,const FMOutputSpec *out,const FMCommand *cmd,uint64_t now){
    if(!a||!b||!cmd||!fm_output_compatible(in)||!fm_output_compatible(out)||
       out->rate!=b->endpoint.rate||out->channels!=b->endpoint.channels||
       out->frames!=b->buffer_frames||cmd->duration_ms==0||cmd->duration_ms>10000)return NULL;
    FMPrivateRuntime *r=calloc(1,sizeof(*r));if(!r)return NULL;
    fm_digital_init(&r->digital);
    if(!fm_interlock_init(&r->gate,now,cmd->duration_ms)){free(r);return NULL;}
    r->in=*in;r->out=*out;
    r->path=fm_duplex_create(in,out);r->mono=calloc(out->frames,sizeof(double));
    if(!r->path||!r->mono||fm_digital_prepare(&r->digital,a,b,cmd,now,&r->token)!=FM_D_OK){
        fm_private_destroy(r);return NULL;
    }
    return r;
}
static int live(FMPrivateRuntime *r,uint64_t now){
    if(!r||r->receipt.closed)return 0;
    if(!fm_interlock_poll(&r->gate,now)){fm_private_stop(r,fm_interlock_reasons(&r->gate));return 0;}
    return 1;
}
FMPrivateResult fm_private_generate(FMPrivateRuntime *r,const FMReadinessProfile *fresh,
    uint64_t now,uint64_t sequence,float *dst,size_t values,size_t *written){
    if(written)*written=0;
    if(!r)return FM_RT_REFUSED;
    if(!written||!dst||values!=(size_t)r->out.frames*r->out.channels){fm_private_stop(r,FM_R3_FAULT);return FM_RT_REFUSED;}
    memset(dst,0,values*sizeof(float));
    if(!live(r,now))return FM_RT_REFUSED;
    if(sequence!=r->receipt.output_blocks||!fresh){fm_private_stop(r,FM_R3_FAULT);return FM_RT_REFUSED;}
    size_t n=0;
    FMDigitalResult status=fm_digital_block(&r->digital,fresh,r->token,now,r->mono,r->out.frames,r->out.frames,&n);
    if((status!=FM_D_OK&&status!=FM_D_DONE)||!n||n>r->out.frames||
       !fm_duplex_submit(r->path,r->mono,r->out.frames)||!fm_duplex_output(r->path,dst,values)){
        memset(dst,0,values*sizeof(float));fm_private_stop(r,FM_R3_FAULT);return FM_RT_REFUSED;
    }
    r->receipt.output_frames+=n;r->receipt.output_blocks++;
    r->receipt.padding_frames+=r->out.frames-n;*written=n;
    if(status==FM_D_DONE){fm_private_stop(r,FM_R3_STOP);return FM_RT_DONE;}
    return FM_RT_BLOCK;
}
int fm_private_accept(FMPrivateRuntime *r,uint64_t now,uint64_t sequence,
    const float *src,size_t values,float *dst,size_t capacity){
    if(!r)return 0;
    size_t expected=(size_t)r->in.frames*r->in.channels;
    if(!src||!dst||src==dst||values!=expected||capacity!=expected){
        fm_private_stop(r,FM_R3_FAULT);return 0;
    }
    /* src and dst must be disjoint caller-owned private memory. */
    if(!live(r,now)){memset(dst,0,capacity*sizeof(float));return 0;}
    if(sequence!=r->receipt.input_blocks||!fm_duplex_input(r->path,src,values)||
       !fm_duplex_read(r->path,dst,capacity)){
        memset(dst,0,capacity*sizeof(float));fm_private_stop(r,FM_R3_FAULT);return 0;
    }
    r->receipt.input_blocks++;r->receipt.input_frames+=r->in.frames;return 1;
}
