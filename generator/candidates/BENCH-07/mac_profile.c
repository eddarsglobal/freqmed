/* SPDX-License-Identifier: Apache-2.0 */
/* Read-only live HAL descriptor collector. No native audio stream opened. */
#include "mac_profile.h"
#include <stdlib.h>
#include <stddef.h>
#include <string.h>
static int read_scalar(AudioObjectID id,AudioObjectPropertySelector selector,void *value,UInt32 bytes){
    AudioObjectPropertyAddress a={selector,kAudioObjectPropertyScopeGlobal,kAudioObjectPropertyElementMain};
    UInt32 got=bytes;
    return AudioObjectGetPropertyData(id,&a,0,NULL,&got,value)==noErr&&got==bytes;
}
static int stream_count(AudioDeviceID id,AudioObjectPropertyScope scope){
    AudioObjectPropertyAddress a={kAudioDevicePropertyStreams,scope,kAudioObjectPropertyElementMain};
    UInt32 size=0;
    if(AudioObjectGetPropertyDataSize(id,&a,0,NULL,&size)!=noErr||
       size%sizeof(AudioStreamID)||size>16*sizeof(AudioStreamID))return -1;
    return (int)(size/sizeof(AudioStreamID));
}
static int one_stream(AudioDeviceID id,AudioObjectPropertyScope scope,AudioStreamID *stream){
    AudioObjectPropertyAddress a={kAudioDevicePropertyStreams,scope,kAudioObjectPropertyElementMain};
    UInt32 size=sizeof(*stream);
    return stream_count(id,scope)==1&&AudioObjectGetPropertyData(id,&a,0,NULL,&size,stream)==noErr&&size==sizeof(*stream)&&*stream;
}
static int channel_count(AudioDeviceID id,AudioObjectPropertyScope scope){
    AudioObjectPropertyAddress a={kAudioDevicePropertyStreamConfiguration,scope,kAudioObjectPropertyElementMain};
    UInt32 size=0;
    if(AudioObjectGetPropertyDataSize(id,&a,0,NULL,&size)!=noErr||
       size<offsetof(AudioBufferList,mBuffers)||size>65536U)return -1;
    AudioBufferList *p=calloc(1,size);if(!p)return -1;
    UInt32 got=size;int n=-1;
    if(AudioObjectGetPropertyData(id,&a,0,NULL,&got,p)==noErr&&got<=size&&
       got>=offsetof(AudioBufferList,mBuffers)&&p->mNumberBuffers==1&&
       (got-offsetof(AudioBufferList,mBuffers))/sizeof(AudioBuffer)>=1&&
       p->mBuffers[0].mNumberChannels<=64)n=(int)p->mBuffers[0].mNumberChannels;
    free(p);return n;
}
static int spec(AudioStreamID stream,AudioObjectPropertySelector selector,UInt32 frames,FMOutputSpec *out){
    AudioStreamBasicDescription d={0};
    if(!read_scalar(stream,selector,&d,sizeof(d)))return 0;
    *out=(FMOutputSpec){d.mSampleRate,frames,d.mChannelsPerFrame,d.mFormatID,d.mFormatFlags,
                        d.mBitsPerChannel,d.mBytesPerFrame,d.mFramesPerPacket,d.mBytesPerPacket};
    return 1;
}
int fm_native7_spec_equal(const FMOutputSpec *a,const FMOutputSpec *b){
    return a->rate==b->rate&&a->frames==b->frames&&a->channels==b->channels&&a->format==b->format&&
        a->flags==b->flags&&a->bits==b->bits&&a->bytes_frame==b->bytes_frame&&
        a->frames_packet==b->frames_packet&&a->bytes_packet==b->bytes_packet;
}
static int endpoint(AudioDeviceID id,AudioObjectPropertyScope scope,AudioObjectPropertyScope opposite,FMNative7Endpoint *e){
    UInt32 frames=0,alive=0;Float64 rate=0;
    memset(e,0,sizeof(*e));e->device=id;
    if(!id||!read_scalar(id,kAudioDevicePropertyDeviceIsAlive,&alive,sizeof(alive))||alive!=1||
       !read_scalar(id,kAudioDevicePropertyDeviceIsRunningSomewhere,&e->running,sizeof(e->running))||
       !read_scalar(id,kAudioDevicePropertyTransportType,&e->transport,sizeof(e->transport))||
       !read_scalar(id,kAudioDevicePropertyBufferFrameSize,&frames,sizeof(frames))||
       !read_scalar(id,kAudioDevicePropertyNominalSampleRate,&rate,sizeof(rate))||
       !one_stream(id,scope,&e->stream)||
       !spec(e->stream,kAudioStreamPropertyVirtualFormat,frames,&e->logical)||
       !spec(e->stream,kAudioStreamPropertyPhysicalFormat,frames,&e->physical))return 0;
    e->opposite_streams=stream_count(id,opposite);
    int n=channel_count(id,scope);
    return n>0&&(UInt32)n==e->logical.channels&&rate==e->logical.rate;
}
static int defaults(AudioDeviceID *in,AudioDeviceID *out){
    return read_scalar(kAudioObjectSystemObject,kAudioHardwarePropertyDefaultInputDevice,in,sizeof(*in))&&
           read_scalar(kAudioObjectSystemObject,kAudioHardwarePropertyDefaultOutputDevice,out,sizeof(*out));
}
int fm_native7_capture(FMNative7Pair *pair){
    if(!pair)return 0;
    AudioDeviceID i=0,o=0,ia=0,oa=0;
    return defaults(&i,&o)&&i&&o&&i!=o&&
        endpoint(i,kAudioObjectPropertyScopeInput,kAudioObjectPropertyScopeOutput,&pair->in)&&
        endpoint(o,kAudioObjectPropertyScopeOutput,kAudioObjectPropertyScopeInput,&pair->out)&&
        defaults(&ia,&oa)&&i==ia&&o==oa;
}
static int same_endpoint(const FMNative7Endpoint *a,const FMNative7Endpoint *b){
    return a->device==b->device&&a->stream==b->stream&&a->running==b->running&&
        a->transport==b->transport&&a->opposite_streams==b->opposite_streams&&
        fm_native7_spec_equal(&a->logical,&b->logical)&&fm_native7_spec_equal(&a->physical,&b->physical);
}
int fm_native7_pair_equal(const FMNative7Pair *a,const FMNative7Pair *b){
    return a&&b&&same_endpoint(&a->in,&b->in)&&same_endpoint(&a->out,&b->out);
}
static int layout(const FMNative7Endpoint *e){
    return (e->transport==kAudioDeviceTransportTypeBuiltIn||e->transport==kAudioDeviceTransportTypeUSB)&&
        fm_output_compatible(&e->logical)&&fm_output_compatible(&e->physical)&&
        fm_native7_spec_equal(&e->logical,&e->physical);
}
int fm_native7_layout_ready(const FMNative7Pair *p){
    return p&&p->in.device!=p->out.device&&layout(&p->in)&&layout(&p->out);
}
