/* SPDX-License-Identifier: Apache-2.0 */
/* Native backend SOURCE REVIEW ONLY. Never linked by BENCH-07 qualification.
 * Admission remains hard denied in duplex.c. A future admitted revision must
 * bind independently verified safety evidence, real-time stop and lifecycle. */
#include <CoreAudio/CoreAudio.h>
#include "mac_profile.h"
#include <stdlib.h>
#include <string.h>
typedef struct {
    AudioDeviceID in_id,out_id;
    AudioDeviceIOProcID in_proc,out_proc;
    FMOutputSpec in,out;
    FMDuplex *path;
    FMNative7Pair bound;
    int in_attempted,out_attempted;
} FMNative7;
static int buffer_ok(const AudioBufferList *list,const FMOutputSpec *s){
    return list&&list->mNumberBuffers==1&&list->mBuffers[0].mData&&
        list->mBuffers[0].mNumberChannels==s->channels&&
        list->mBuffers[0].mDataByteSize==(size_t)s->frames*s->bytes_frame;
}
static OSStatus input_proc(AudioObjectID id,const AudioTimeStamp *now,
    const AudioBufferList *input,const AudioTimeStamp *it,
    AudioBufferList *output,const AudioTimeStamp *ot,void *context){
    (void)now;(void)it;(void)ot;
    FMNative7 *p=context;
    if(!p)return kAudioHardwareIllegalOperationError;
    if(!fm_duplex_physical_allowed()||id!=p->in_id||output->mNumberBuffers!=0||
       !buffer_ok(input,&p->in)||!fm_duplex_input(p->path,input->mBuffers[0].mData,
                                                 (size_t)p->in.frames*p->in.channels)){
        fm_duplex_stop(p->path);return kAudioHardwareIllegalOperationError;
    }return noErr;
}
static OSStatus output_proc(AudioObjectID id,const AudioTimeStamp *now,
    const AudioBufferList *input,const AudioTimeStamp *it,
    AudioBufferList *output,const AudioTimeStamp *ot,void *context){
    (void)now;(void)it;(void)ot;
    FMNative7 *p=context;
    if(!p)return kAudioHardwareIllegalOperationError;
    if(!buffer_ok(output,&p->out)){fm_duplex_stop(p->path);return kAudioHardwareIllegalOperationError;}
    if(!fm_duplex_physical_allowed()||id!=p->out_id||input->mNumberBuffers!=0||
       !fm_duplex_output(p->path,output->mBuffers[0].mData,(size_t)p->out.frames*p->out.channels)){
        memset(output->mBuffers[0].mData,0,output->mBuffers[0].mDataByteSize);
        fm_duplex_stop(p->path);return kAudioHardwareIllegalOperationError;
    }return noErr;
}
/* One control owner. Context and path remain allocated until the OS has
 * released both IOProc IDs and every control worker has joined. */
FMNative7 *fm_native7_create(const FMNative7Pair *pair){
    if(!fm_native7_layout_ready(pair))return NULL;
    const FMOutputSpec *in=&pair->in.logical,*out=&pair->out.logical;
    FMNative7 *p=calloc(1,sizeof(*p));if(!p)return NULL;
    p->bound=*pair;p->in_id=pair->in.device;p->out_id=pair->out.device;p->in=*in;p->out=*out;
    p->path=fm_duplex_create(in,out);if(!p->path){free(p);return NULL;}return p;
}
int fm_native7_submit(FMNative7 *p,const double *mono,size_t frames){
    return p&&fm_duplex_physical_allowed()&&fm_duplex_submit(p->path,mono,frames);
}
int fm_native7_read(FMNative7 *p,float *dst,size_t values){
    return p&&fm_duplex_physical_allowed()&&fm_duplex_read(p->path,dst,values);
}
/* Stop before destroy, retaining all uncertain resources on failure. */
OSStatus fm_native7_stop(FMNative7 *p){
    if(!p)return kAudioHardwareIllegalOperationError;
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
    if(!p||!fm_duplex_physical_allowed()||fm_duplex_stopped(p->path)||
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
OSStatus fm_native7_destroy_after_join(FMNative7 *p){
    if(!p)return kAudioHardwareIllegalOperationError;
    OSStatus s=fm_native7_stop(p);
    if(s!=noErr||p->in_proc||p->out_proc||p->in_attempted||p->out_attempted)
        return s!=noErr?s:kAudioHardwareIllegalOperationError;
    fm_duplex_destroy(p->path);free(p);return noErr;
}
