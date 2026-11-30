/* SPDX-License-Identifier: Apache-2.0 */
/* Metadata only. Reuse the previously qualified native descriptor collector. */
#include "bench06_prefix.inc"
static void bench08_hex(const char *v){
    for(const unsigned char *p=(const unsigned char *)v;*p;p++)printf("%02x",(unsigned)*p);
}
static int bench08_model(AudioDeviceID id,char *out,size_t cap){
    CFStringRef v=NULL;
    if(!scalar(id,kAudioDevicePropertyModelUID,&v,sizeof(v))||!v)return 0;
    int ok=CFGetTypeID(v)==CFStringGetTypeID()&&
        CFStringGetCString(v,out,(CFIndex)cap,kCFStringEncodingUTF8)&&out[0]!=0;
    CFRelease(v);return ok;
}
int main(void){
    AudioDeviceID in=0,out=0,ia=0,oa=0,ids[256]={0};
    AudioObjectPropertyAddress a={kAudioHardwarePropertyDevices,kAudioObjectPropertyScopeGlobal,kAudioObjectPropertyElementMain};
    UInt32 size=0;
    if(!defaults(&in,&out)||!in||!out||in==out||
       AudioObjectGetPropertyDataSize(kAudioObjectSystemObject,&a,0,NULL,&size)!=noErr||
       !size||size>sizeof(ids)||size%sizeof(ids[0]))return 75;
    UInt32 got=size;
    if(AudioObjectGetPropertyData(kAudioObjectSystemObject,&a,0,NULL,&got,ids)!=noErr||got!=size)return 75;
    if(!endpoint(out,kAudioDevicePropertyScopeOutput,'O')||
       !endpoint(in,kAudioDevicePropertyScopeInput,'I')||
       !stream_descriptors(out,kAudioDevicePropertyScopeOutput,'O')||
       !stream_descriptors(in,kAudioDevicePropertyScopeInput,'I'))return 75;
    for(size_t i=0;i<got/sizeof(ids[0]);i++){
        AudioDeviceID id=ids[i];if(!id)return 75;
        char u[1024]={0},m[1024]={0};
        int ic=channels(id,kAudioDevicePropertyScopeInput),oc=channels(id,kAudioDevicePropertyScopeOutput);
        long long alive=prop(id,kAudioDevicePropertyDeviceIsAlive,kAudioObjectPropertyScopeGlobal);
        long long running=prop(id,kAudioDevicePropertyDeviceIsRunningSomewhere,kAudioObjectPropertyScopeGlobal);
        long long clock=prop(id,kAudioDevicePropertyClockDomain,kAudioObjectPropertyScopeGlobal);
        printf("M\t%u\t%s\t%d\t%d\t%lld\t%lld\t%lld\t%d\t%d\t",
               (unsigned)id,route(id),ic,oc,alive,running,clock,id==in,id==out);
        if(uid(id,u,sizeof(u)))bench08_hex(u);else putchar('-');
        putchar('\t');
        if(bench08_model(id,m,sizeof(m)))bench08_hex(m);else putchar('-');
        putchar('\n');
    }
    if(!defaults(&ia,&oa)||in!=ia||out!=oa)return 75;
    return 0;
}
