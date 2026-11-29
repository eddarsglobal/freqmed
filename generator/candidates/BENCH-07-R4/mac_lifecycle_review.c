/* SPDX-License-Identifier: Apache-2.0 */
/* BENCH-07 R4 native backend SOURCE REVIEW ONLY. Never linked by BENCH-07 qualification.
 * Admission remains hard denied in duplex.c. A future admitted revision must
 * bind independently verified safety evidence, real-time stop and lifecycle. */
#include <CoreAudio/CoreAudio.h>
#include "mac_profile.h"
#include "boundary.h"
#include <stdlib.h>
#include <string.h>
typedef struct {
    AudioDeviceID in_id,out_id;
    AudioDeviceIOProcID in_proc,out_proc;
    FMOutputSpec in,out;
    FMDuplex *path;
    FMCallbackBoundary boundary;
    FMNative7Pair bound;
    int in_attempted,out_attempted;
} FMNative7;
static int buffer_ok(const AudioBufferList *list,const FMOutputSpec *s){
    return list&&list->mNumberBuffers==1&&list->mBuffers[0].mData&&
        list->mBuffers[0].mNumberChannels==s->channels&&
        list->mBuffers[0].mDataByteSize==(size_t)s->frames*s->bytes_frame;
}
/* Context lifetime must be guaranteed externally, even for rejected entries.
 * These callbacks remain source-only and the physical policy is hard denied. */
static OSStatus input_proc(AudioObjectID id,const AudioTimeStamp *now,
    const AudioBufferList *input,const AudioTimeStamp *it,
    AudioBufferList *output,const AudioTimeStamp *ot,void *context){
    (void)now;(void)it;(void)ot;
    FMNative7 *p=context;
    if(!p||!fm_boundary_enter(&p->boundary,0))return kAudioHardwareIllegalOperationError;
    int ok=fm_duplex_physical_allowed()&&id==p->in_id&&output->mNumberBuffers==0&&
        buffer_ok(input,&p->in)&&fm_duplex_input(p->path,input->mBuffers[0].mData,
                                                 (size_t)p->in.frames*p->in.channels);
    if(!ok){fm_boundary_close(&p->boundary);fm_duplex_stop(p->path);}
    fm_boundary_leave(&p->boundary,0);
    return ok?noErr:kAudioHardwareIllegalOperationError;
}
static OSStatus output_proc(AudioObjectID id,const AudioTimeStamp *now,
    const AudioBufferList *input,const AudioTimeStamp *it,
    AudioBufferList *output,const AudioTimeStamp *ot,void *context){
    (void)now;(void)it;(void)ot;
    FMNative7 *p=context;
    if(!p||!fm_boundary_enter(&p->boundary,1))return kAudioHardwareIllegalOperationError;
    int valid=buffer_ok(output,&p->out);
    int ok=valid&&fm_duplex_physical_allowed()&&id==p->out_id&&input->mNumberBuffers==0&&
        fm_duplex_output(p->path,output->mBuffers[0].mData,(size_t)p->out.frames*p->out.channels);
    if(!ok||fm_boundary_closed(&p->boundary)){
        if(valid)memset(output->mBuffers[0].mData,0,output->mBuffers[0].mDataByteSize);
        fm_boundary_close(&p->boundary);fm_duplex_stop(p->path);ok=0;
    }
    fm_boundary_leave(&p->boundary,1);
    return ok?noErr:kAudioHardwareIllegalOperationError;
}
/* One control owner. Context and path remain allocated until the OS has
 * released both IOProc IDs and every control worker has joined. */
FMNative7 *fm_native7_create(const FMNative7Pair *pair){
    if(!fm_native7_layout_ready(pair))return NULL;
    const FMOutputSpec *in=&pair->in.logical,*out=&pair->out.logical;
    FMNative7 *p=calloc(1,sizeof(*p));if(!p)return NULL;
    if(!fm_boundary_init(&p->boundary)){free(p);return NULL;}
    p->bound=*pair;p->in_id=pair->in.device;p->out_id=pair->out.device;p->in=*in;p->out=*out;
    p->path=fm_duplex_create(in,out);if(!p->path){free(p);return NULL;}return p;
}
int fm_native7_submit(FMNative7 *p,const double *mono,size_t frames){
    if(!p||!fm_boundary_enter(&p->boundary,2))return 0;
    int ok=fm_duplex_physical_allowed()&&fm_duplex_submit(p->path,mono,frames);
    if(!ok){fm_boundary_close(&p->boundary);fm_duplex_stop(p->path);}
    fm_boundary_leave(&p->boundary,2);return ok;
}
int fm_native7_read(FMNative7 *p,float *dst,size_t values){
    if(!p||!fm_boundary_enter(&p->boundary,3))return 0;
    int ok=fm_duplex_physical_allowed()&&fm_duplex_read(p->path,dst,values);
    if(!ok){fm_boundary_close(&p->boundary);fm_duplex_stop(p->path);}
    fm_boundary_leave(&p->boundary,3);return ok;
}
/* Stop before destroy, retaining all uncertain resources on failure. */
OSStatus fm_native7_stop(FMNative7 *p){
    if(!p)return kAudioHardwareIllegalOperationError;
    fm_boundary_close(&p->boundary);
    fm_duplex_stop(p->path);
    OSStatus first=noErr,s;
    if(p->out_attempted){
        s=AudioDeviceStop(p->out_id,p->out_proc);
        if(s==noErr)p->out_attempted=0;else first=s;
    }
    if(p->in_attempted){
        s=AudioDeviceStop(p->in_id,p->in_proc);
        if(s==noErr)p->in_attempted=0;else if(first==noErr)first=s;
    }
    if(!fm_boundary_quiescent(&p->boundary))
        return first!=noErr?first:kAudioHardwareIllegalOperationError;
    if(p->out_proc&&!p->out_attempted){
        s=AudioDeviceDestroyIOProcID(p->out_id,p->out_proc);
        if(s==noErr)p->out_proc=NULL;else if(first==noErr)first=s;
    }
    if(p->in_proc&&!p->in_attempted){
        s=AudioDeviceDestroyIOProcID(p->in_id,p->in_proc);
        if(s==noErr)p->in_proc=NULL;else if(first==noErr)first=s;
    }
    return first;
}
OSStatus fm_native7_start(FMNative7 *p){
    /* Frozen denial: no registration or start is reachable in this revision.
     * A future admitted revision must also bind current verified hardware
     * descriptors, interlocks and a primed/scheduled producer. */
    if(!p||!fm_duplex_physical_allowed()||fm_boundary_closed(&p->boundary)||fm_duplex_stopped(p->path)||
       p->in_proc||p->out_proc)return kAudioHardwareIllegalOperationError;
    FMNative7Pair fresh={0};
    if(!fm_native7_capture(&fresh)||!fm_native7_pair_equal(&p->bound,&fresh)||
       !fm_native7_layout_ready(&fresh)||fresh.in.running||fresh.out.running||
       fresh.in.opposite_streams!=0||fresh.out.opposite_streams!=0)return kAudioHardwareIllegalOperationError;
    AudioDeviceIOProc ic=input_proc,oc=output_proc;
    OSStatus s=AudioDeviceCreateIOProcID(p->in_id,ic,p,&p->in_proc);
    if(s!=noErr||!p->in_proc)goto fail;
    s=AudioDeviceCreateIOProcID(p->out_id,oc,p,&p->out_proc);
    if(s!=noErr||!p->out_proc)goto fail;
    p->in_attempted=1;s=AudioDeviceStart(p->in_id,p->in_proc);if(s!=noErr)goto fail;
    p->out_attempted=1;s=AudioDeviceStart(p->out_id,p->out_proc);if(s!=noErr)goto fail;
    return noErr;
fail:
    { OSStatus cleanup=fm_native7_stop(p);
      return cleanup!=noErr?cleanup:(s!=noErr?s:kAudioHardwareIllegalOperationError); }
}
/* Caller must have joined the control producer/consumer first. No claim of
 * physical callback quiescence from a software flag. */
/* no_future_callbacks is an externally established lifetime fact, not an
 * admission flag. A zero active mask alone cannot attest OS detachment. */
OSStatus fm_native7_destroy_after_join(FMNative7 *p,int no_future_callbacks){
    if(!p)return kAudioHardwareIllegalOperationError;
    OSStatus s=fm_native7_stop(p);
    if(s!=noErr||p->in_proc||p->out_proc||p->in_attempted||p->out_attempted)
        return s!=noErr?s:kAudioHardwareIllegalOperationError;
    if(!fm_boundary_releasable(&p->boundary,no_future_callbacks,1))
        return kAudioHardwareIllegalOperationError;
    fm_duplex_destroy(p->path);free(p);return noErr;
}
