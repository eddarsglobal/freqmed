/* SPDX-License-Identifier: Apache-2.0 */
#include "duplex.h"
#include <math.h>
#include <stdio.h>
#define C(x) do{if(!(x)){fprintf(stderr,"FAIL %d\n",__LINE__);return 1;}n++;}while(0)
int main(void){
    unsigned n=0;FMOutputSpec in={44100,3,1,0x6c70636d,9,32,4,1,4},out={44100,2,2,0x6c70636d,9,32,8,1,8};
    double mono[2]={0.25,-0.5};float src[3]={-0.125f,0.25f,0.5f},a[3],b[4];
    C(!fm_duplex_physical_allowed());C(!fm_duplex_create(NULL,&out));
    FMOutputSpec bad=in;bad.bits=24;C(!fm_duplex_create(&bad,&out));
    FMDuplex *d=fm_duplex_create(&in,&out);C(d);C(!fm_duplex_stopped(d));
    C(fm_duplex_submit(d,mono,2));C(fm_duplex_input(d,src,3));
    C(fm_duplex_read(d,a,3));C(a[0]==src[0]&&a[1]==src[1]&&a[2]==src[2]);
    C(fm_duplex_output(d,b,4));C(b[0]==0.25f&&b[1]==0.25f&&b[2]==-0.5f&&b[3]==-0.5f);
    fm_duplex_stop(d);fm_duplex_stop(d);C(fm_duplex_stopped(d));C(!fm_duplex_submit(d,mono,2));
    C(!fm_duplex_input(d,src,3));C(!fm_duplex_output(d,b,4)&&b[0]==0&&b[3]==0);
    C(!fm_duplex_read(d,a,3)&&a[0]==0&&a[2]==0);fm_duplex_destroy(d);
    d=fm_duplex_create(&in,&out);C(d);C(!fm_duplex_output(d,b,4));C(fm_duplex_stopped(d));C(!fm_duplex_input(d,src,3));fm_duplex_destroy(d);
    d=fm_duplex_create(&in,&out);C(d);for(unsigned k=0;k<4;k++)C(fm_duplex_input(d,src,3));
    C(!fm_duplex_input(d,src,3));C(fm_duplex_stopped(d));C(!fm_duplex_submit(d,mono,2));fm_duplex_destroy(d);
    d=fm_duplex_create(&in,&out);C(d);src[0]=NAN;C(!fm_duplex_input(d,src,3));C(fm_duplex_stopped(d));fm_duplex_destroy(d);
    d=fm_duplex_create(&in,&out);C(d);C(!fm_duplex_submit(d,mono,1));C(fm_duplex_stopped(d));fm_duplex_destroy(d);
    C(!fm_duplex_physical_allowed());printf("BENCH07_DUPLEX_ASSERTIONS=%u PASS\n",n);return 0;
}
