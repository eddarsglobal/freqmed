/* SPDX-License-Identifier: Apache-2.0 */
/* Targeted metadata only; no stream registration, device start or setter. */
#include "bench01_prefix.inc"
#include <errno.h>
static void fm8r2_hex(const char *v){
    for(const unsigned char *p=(const unsigned char *)v;*p;p++)printf("%02x",(unsigned)*p);
}
static void fm8r2_text(AudioDeviceID id,AudioObjectPropertySelector sel){
    CFStringRef v=NULL;char s[1024]={0};
    if(!scalar(id,sel,&v,sizeof(v))||!v){putchar('-');return;}
    int ok=CFGetTypeID(v)==CFStringGetTypeID()&&
        CFStringGetCString(v,s,(CFIndex)sizeof(s),kCFStringEncodingUTF8)&&s[0]!=0;
    CFRelease(v);
    if(ok)fm8r2_hex(s);else putchar('-');
}
static int fm8r2_list(void){
    AudioObjectPropertyAddress a={kAudioHardwarePropertyDevices,kAudioObjectPropertyScopeGlobal,kAudioObjectPropertyElementMain};
    AudioDeviceID ids[256]={0};UInt32 size=0;
    if(AudioObjectGetPropertyDataSize(kAudioObjectSystemObject,&a,0,NULL,&size)!=noErr||
       !size||size>sizeof(ids)||size%sizeof(ids[0]))return 75;
    UInt32 got=size;
    if(AudioObjectGetPropertyData(kAudioObjectSystemObject,&a,0,NULL,&got,ids)!=noErr||got!=size)return 75;
    for(size_t i=0;i<got/sizeof(ids[0]);i++){
        if(!ids[i])return 75;
        char u[1024]={0};
        printf("L\t%u\t",(unsigned)ids[i]);
        if(uid(ids[i],u,sizeof(u)))fm8r2_hex(u);else putchar('-');
        putchar('\n');
    }return 0;
}
static long long fm8r2_prop(AudioDeviceID id,AudioObjectPropertySelector sel){
    UInt32 v=0;return scalar(id,sel,&v,sizeof(v))?(long long)v:-1LL;
}
int main(int argc,char **argv){
    if(argc==1)return fm8r2_list();
    if(argc!=2)return 75;
    char *end=NULL;errno=0;unsigned long n=strtoul(argv[1],&end,10);
    if(errno||!end||*end||!n||n>UINT32_MAX)return 75;
    AudioDeviceID id=(AudioDeviceID)n;char u[1024]={0};
    if(!uid(id,u,sizeof(u)))return 75;
    printf("D\t%u\t%s\t%lld\t%d\t%d\t%lld\t%lld\t%lld\t",(unsigned)id,route(id),
        fm8r2_prop(id,kAudioDevicePropertyTransportType),
        channels(id,kAudioDevicePropertyScopeInput),channels(id,kAudioDevicePropertyScopeOutput),
        fm8r2_prop(id,kAudioDevicePropertyDeviceIsAlive),
        fm8r2_prop(id,kAudioDevicePropertyDeviceIsRunningSomewhere),
        fm8r2_prop(id,kAudioDevicePropertyClockDomain));
    fm8r2_hex(u);putchar('\t');
    fm8r2_text(id,kAudioDevicePropertyModelUID);putchar('\t');
    fm8r2_text(id,kAudioObjectPropertyName);putchar('\t');
    fm8r2_text(id,kAudioObjectPropertyManufacturer);putchar('\n');
    return 0;
}
