/* SPDX-License-Identifier: Apache-2.0 */
#ifndef FM_BENCH07_MAC_PROFILE_H
#define FM_BENCH07_MAC_PROFILE_H
#include <CoreAudio/CoreAudio.h>
#include "duplex.h"
typedef struct {
    AudioDeviceID device;
    AudioStreamID stream;
    FMOutputSpec logical,physical;
    UInt32 running,transport;
    int opposite_streams;
} FMNative7Endpoint;
typedef struct { FMNative7Endpoint in,out; } FMNative7Pair;
int fm_native7_spec_equal(const FMOutputSpec *a,const FMOutputSpec *b);
int fm_native7_capture(FMNative7Pair *pair);
int fm_native7_pair_equal(const FMNative7Pair *a,const FMNative7Pair *b);
int fm_native7_layout_ready(const FMNative7Pair *p);
#endif
