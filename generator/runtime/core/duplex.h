/* SPDX-License-Identifier: Apache-2.0 */
#ifndef FM_BENCH07_DUPLEX_H
#define FM_BENCH07_DUPLEX_H
#include "output_resource.h"
typedef struct FMDuplex FMDuplex;
/* Output producer and input consumer: control worker. Native callbacks own
 * their respective opposite ends. Stop is atomic; destroy only after join. */
FMDuplex *fm_duplex_create(const FMOutputSpec *in,const FMOutputSpec *out);
int fm_duplex_submit(FMDuplex *d,const double *mono,size_t frames);
int fm_duplex_output(FMDuplex *d,float *dst,size_t values);
int fm_duplex_input(FMDuplex *d,const float *src,size_t values);
int fm_duplex_read(FMDuplex *d,float *dst,size_t values);
void fm_duplex_stop(FMDuplex *d);
int fm_duplex_stopped(const FMDuplex *d);
void fm_duplex_destroy(FMDuplex *d);
/* Frozen admission policy, no runtime override. */
int fm_duplex_physical_allowed(void);
#endif
