/* SPDX-License-Identifier: Apache-2.0 */
#include "duplex.h"
#include "transport.h"
#include "rt_queue.h"
#include <math.h>
#include <stdatomic.h>
#include <stdlib.h>
#include <string.h>
struct FMDuplex { FMRTQueue *in,*out; FMTransport *converter; float *scratch; size_t iv,ov,frames; atomic_uint stopped; };
int fm_duplex_physical_allowed(void){return 0;}
int fm_duplex_stopped(const FMDuplex *d){return !d||atomic_load_explicit(&d->stopped,memory_order_acquire)!=0;}
void fm_duplex_stop(FMDuplex *d){if(d){atomic_store_explicit(&d->stopped,1,memory_order_release);fm_rt_stop(d->in);fm_rt_stop(d->out);}}
void fm_duplex_destroy(FMDuplex *d){if(d){fm_duplex_stop(d);fm_rt_destroy(d->in);fm_rt_destroy(d->out);fm_transport_destroy(d->converter);free(d->scratch);free(d);}}
FMDuplex *fm_duplex_create(const FMOutputSpec *in,const FMOutputSpec *out){
    if(!fm_output_compatible(in)||!fm_output_compatible(out))return NULL;
    FMDuplex *d=calloc(1,sizeof(*d));if(!d)return NULL;
    atomic_init(&d->stopped,0);if(!atomic_is_lock_free(&d->stopped)){free(d);return NULL;}
    d->iv=(size_t)in->frames*in->channels;d->ov=(size_t)out->frames*out->channels;d->frames=out->frames;
    d->in=fm_rt_create(d->iv);d->out=fm_rt_create(d->ov);
    d->converter=fm_transport_create(out->frames,1,out->frames,out->channels);d->scratch=calloc(d->ov,sizeof(float));
    if(!d->in||!d->out||!d->converter||!d->scratch){fm_duplex_destroy(d);return NULL;}return d;
}
int fm_duplex_submit(FMDuplex *d,const double *mono,size_t frames){
    if(fm_duplex_stopped(d))return 0;
    size_t written=0;
    if(frames!=d->frames||!fm_transport_push(d->converter,mono,frames)||
       !fm_transport_take(d->converter,d->scratch,d->ov,&written)||written!=frames||
       fm_duplex_stopped(d)||!fm_rt_push(d->out,d->scratch,d->ov)){fm_duplex_stop(d);return 0;}
    return !fm_duplex_stopped(d);
}
static int receive(FMDuplex *d,FMRTQueue *q,float *dst,size_t n,size_t expected){
    if(!d||!dst||n!=expected){fm_duplex_stop(d);return 0;}
    if(fm_duplex_stopped(d)||!fm_rt_pop(q,dst,n)||fm_duplex_stopped(d)){
        memset(dst,0,n*sizeof(float));fm_duplex_stop(d);return 0;
    }return 1;
}
int fm_duplex_output(FMDuplex *d,float *dst,size_t n){return d?receive(d,d->out,dst,n,d->ov):0;}
int fm_duplex_read(FMDuplex *d,float *dst,size_t n){return d?receive(d,d->in,dst,n,d->iv):0;}
int fm_duplex_input(FMDuplex *d,const float *src,size_t n){
    if(fm_duplex_stopped(d))return 0;
    if(!src||n!=d->iv){fm_duplex_stop(d);return 0;}
    for(size_t i=0;i<n;i++)if(!isfinite(src[i])){fm_duplex_stop(d);return 0;}
    if(!fm_rt_push(d->in,src,n)||fm_duplex_stopped(d)){fm_duplex_stop(d);return 0;}return 1;
}
