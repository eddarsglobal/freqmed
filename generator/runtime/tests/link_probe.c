/* SPDX-License-Identifier: Apache-2.0 */
/* Check the new static-library integration boundary without executing any engine. */
#include "runtime.h"
#include "r63_bridge.h"
static uint32_t (*volatile admission_symbol)(void)=fm_r64_admission_checks;
static FMPrivateRuntime *(*volatile create_symbol)(const FMReadinessProfile *,const FMReadinessProfile *,
    const FMOutputSpec *,const FMOutputSpec *,const FMCommand *,uint64_t)=fm_private_create;
static void (*volatile destroy_symbol)(FMPrivateRuntime *)=fm_private_destroy;
int main(void) {
    return !(admission_symbol && create_symbol && destroy_symbol);
}
