/* SPDX-License-Identifier: Apache-2.0 */
#include "boundary.h"
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#define C(x) do{if(!(x)){fprintf(stderr,"FAIL line %d\n",__LINE__);return 1;}n++;}while(0)
typedef struct { FMCallbackBoundary gate;pthread_mutex_t mutex;pthread_cond_t cond;unsigned ready,release,refused;unsigned payload[2]; } Test;
typedef struct { Test *t;unsigned slot; } Job;
static void ck(int rc){if(rc)abort();}
static void *hold(void *arg){
    Job *j=arg;Test *t=j->t;unsigned bit=1U<<j->slot;
    if(!fm_boundary_enter(&t->gate,j->slot))abort();
    ck(pthread_mutex_lock(&t->mutex));t->ready|=bit;ck(pthread_cond_broadcast(&t->cond));
    while(!t->release)ck(pthread_cond_wait(&t->cond,&t->mutex));
    ck(pthread_mutex_unlock(&t->mutex));
    t->payload[j->slot]=j->slot+1;
    fm_boundary_leave(&t->gate,j->slot);
    if(fm_boundary_enter(&t->gate,j->slot))abort();
    ck(pthread_mutex_lock(&t->mutex));t->refused|=bit;ck(pthread_mutex_unlock(&t->mutex));return NULL;
}
int main(void){
    unsigned n=0;FMCallbackBoundary b;
    C(!fm_boundary_init(NULL));C(fm_boundary_init(&b));C(!fm_boundary_closed(&b));
    C(!fm_boundary_quiescent(&b));C(!fm_boundary_enter(NULL,0));C(!fm_boundary_enter(&b,4));
    C(fm_boundary_enter(&b,0));C(!fm_boundary_enter(&b,0));C(fm_boundary_enter(&b,1));
    C(fm_boundary_enter(&b,2));C(fm_boundary_enter(&b,3));C(fm_boundary_active(&b)==15);
    fm_boundary_close(&b);C(fm_boundary_closed(&b));C(!fm_boundary_quiescent(&b));
    C(!fm_boundary_releasable(&b,1,1));C(!fm_boundary_enter(&b,0));
    for(unsigned i=0;i<4;i++)fm_boundary_leave(&b,i);
    C(fm_boundary_quiescent(&b));C(!fm_boundary_enter(&b,3));
    C(!fm_boundary_releasable(&b,0,1));C(!fm_boundary_releasable(&b,1,0));C(fm_boundary_releasable(&b,1,1));
    fm_boundary_close(&b);C(fm_boundary_quiescent(&b));
    Test t={0};C(fm_boundary_init(&t.gate));ck(pthread_mutex_init(&t.mutex,NULL));ck(pthread_cond_init(&t.cond,NULL));
    pthread_t threads[2];Job jobs[2]={{&t,0},{&t,1}};
    for(unsigned i=0;i<2;i++){
        ck(pthread_create(&threads[i],NULL,hold,&jobs[i]));ck(pthread_mutex_lock(&t.mutex));
        while(!(t.ready&(1U<<i)))ck(pthread_cond_wait(&t.cond,&t.mutex));
        ck(pthread_mutex_unlock(&t.mutex));
    }
    C(fm_boundary_active(&t.gate)==3);fm_boundary_close(&t.gate);
    C(!fm_boundary_enter(&t.gate,2));C(!fm_boundary_quiescent(&t.gate));C(!fm_boundary_releasable(&t.gate,1,1));
    ck(pthread_mutex_lock(&t.mutex));t.release=1;ck(pthread_cond_broadcast(&t.cond));ck(pthread_mutex_unlock(&t.mutex));
    for(unsigned i=0;i<2;i++)ck(pthread_join(threads[i],NULL));
    C(t.refused==3);C(t.payload[0]==1&&t.payload[1]==2);C(fm_boundary_quiescent(&t.gate));
    C(fm_boundary_releasable(&t.gate,1,1));ck(pthread_cond_destroy(&t.cond));ck(pthread_mutex_destroy(&t.mutex));
    printf("BENCH07_R4_BOUNDARY_ASSERTIONS=%u PASS\n",n);return 0;
}
