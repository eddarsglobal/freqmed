/* SPDX-License-Identifier: Apache-2.0 */
#include "scheduler.h"
#include <pthread.h>
#include <stdlib.h>
typedef struct {
    pthread_mutex_t mutex;pthread_cond_t cond;
    uint64_t seq,limit;unsigned ready,done;int release,stop,failed;
    FMLaneWork lane;void *ctx;
} Sync;
typedef struct { Sync *s;unsigned lane; } Worker;
/* Unexpected synchronization primitive failure is process-fatal in this
 * private candidate, rather than freeing storage still referenced by workers. */
static void checked(int rc){if(rc)abort();}
static void lock(Sync *s){checked(pthread_mutex_lock(&s->mutex));}
static void unlock(Sync *s){checked(pthread_mutex_unlock(&s->mutex));}
static void wake(Sync *s){checked(pthread_cond_broadcast(&s->cond));}
static void fm_scheduler_wait(Sync *s){checked(pthread_cond_wait(&s->cond,&s->mutex));}
static void fail(Sync *s){s->failed=1;s->stop=1;wake(s);}
static void *worker(void *arg){
    Worker *w=arg;Sync *s=w->s;unsigned bit=1U<<w->lane;
    for(uint64_t k=0;k<s->limit;k++){
        lock(s);while(!s->stop&&s->seq!=k)fm_scheduler_wait(s);
        if(s->stop){unlock(s);break;}unlock(s);
        int ok=s->lane(s->ctx,w->lane,0,k);
        lock(s);if(!ok)fail(s);
        if(s->stop){unlock(s);break;}
        s->ready|=bit;wake(s);
        while(!s->stop&&!s->release)fm_scheduler_wait(s);
        if(s->stop){unlock(s);break;}unlock(s);
        ok=s->lane(s->ctx,w->lane,1,k);
        lock(s);if(!ok)fail(s);
        if(s->stop){unlock(s);break;}
        s->done|=bit;wake(s);unlock(s);
    }return NULL;
}
FMScheduleReceipt fm_schedule_run(uint64_t rounds,FMLaneWork lane,FMOwnerWork owner,void *ctx){
    FMScheduleReceipt r={0};r.failed=1;
    if(!rounds||rounds>100000||!lane||!owner)return r;
    Sync s={0};s.limit=rounds;s.lane=lane;s.ctx=ctx;
    if(pthread_mutex_init(&s.mutex,NULL))return r;
    if(pthread_cond_init(&s.cond,NULL)){checked(pthread_mutex_destroy(&s.mutex));return r;}
    Worker w[2]={{&s,0},{&s,1}};pthread_t t[2];
    for(unsigned i=0;i<2;i++){
        if(pthread_create(&t[i],NULL,worker,&w[i])){lock(&s);fail(&s);unlock(&s);break;}
        r.started++;
    }
    if(r.started==2)for(uint64_t k=0;k<rounds;k++){
        lock(&s);while(!s.stop&&s.ready!=3U)fm_scheduler_wait(&s);
        if(s.stop){unlock(&s);break;}unlock(&s);
        int ok=owner(ctx,k);
        lock(&s);if(!ok)fail(&s);
        if(s.stop){unlock(&s);break;}
        s.release=1;wake(&s);
        while(!s.stop&&s.done!=3U)fm_scheduler_wait(&s);
        if(s.stop){unlock(&s);break;}
        r.rounds++;s.seq++;s.ready=0;s.done=0;s.release=0;wake(&s);unlock(&s);
    }
    lock(&s);s.stop=1;wake(&s);unlock(&s);
    for(unsigned i=0;i<r.started;i++){checked(pthread_join(t[i],NULL));r.joined++;}
    r.failed=s.failed||r.rounds!=rounds||r.joined!=2;
    checked(pthread_cond_destroy(&s.cond));checked(pthread_mutex_destroy(&s.mutex));return r;
}
