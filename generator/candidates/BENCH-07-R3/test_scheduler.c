/* SPDX-License-Identifier: Apache-2.0 */
#include "scheduler.h"
#include <pthread.h>
#include <stdio.h>
#include <stdint.h>
#define C(x) do{if(!(x)){fprintf(stderr,"FAIL line %d\n",__LINE__);return 1;}n++;}while(0)
typedef struct { pthread_t caller,ids[2];uint64_t prep[2],cons[2],value[2],dispatch;int mode; } Test;
static int lane(void *v,unsigned i,unsigned phase,uint64_t k){
    Test *t=v;
    if(pthread_equal(pthread_self(),t->caller))return 0;
    if(!phase){if(t->prep[i]!=k)return 0;t->ids[i]=pthread_self();t->value[i]=k*2+i;t->prep[i]++;return !(t->mode==1&&i==1&&k==3);}
    if(t->cons[i]!=k||t->value[i]!=k*2+i+100)return 0;
    t->cons[i]++;return !(t->mode==3&&i==0&&k==3);
}
static int owner(void *v,uint64_t k){
    Test *t=v;
    if(!pthread_equal(pthread_self(),t->caller)||pthread_equal(t->ids[0],t->ids[1])||t->dispatch!=k)return 0;
    for(unsigned i=0;i<2;i++){if(t->prep[i]!=k+1||t->cons[i]!=k||t->value[i]!=k*2+i)return 0;t->value[i]+=100;}
    t->dispatch++;return !(t->mode==2&&k==3);
}
int main(void){
    unsigned n=0;Test t={0};t.caller=pthread_self();
    FMScheduleReceipt r=fm_schedule_run(0,lane,owner,&t);C(r.failed&&r.started==0);
    r=fm_schedule_run(100001,lane,owner,&t);C(r.failed&&r.started==0);
    r=fm_schedule_run(1,NULL,owner,&t);C(r.failed&&r.started==0);
    r=fm_schedule_run(1,lane,NULL,&t);C(r.failed&&r.started==0);
    r=fm_schedule_run(1000,lane,owner,&t);C(!r.failed);C(r.rounds==1000);C(r.started==2&&r.joined==2);
    C(t.prep[0]==1000&&t.prep[1]==1000);C(t.cons[0]==1000&&t.cons[1]==1000);C(t.dispatch==1000);
    for(int mode=1;mode<=3;mode++){
        t=(Test){0};t.caller=pthread_self();t.mode=mode;r=fm_schedule_run(10,lane,owner,&t);
        C(r.failed);C(r.rounds==3);C(r.started==2&&r.joined==2);C(t.dispatch==(mode==1?3U:4U));
    }
    printf("BENCH07_R3_SCHEDULER_ASSERTIONS=%u PASS\n",n);return 0;
}
