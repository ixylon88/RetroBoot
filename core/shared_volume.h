#ifndef RB_SHARED_VOLUME_H
#define RB_SHARED_VOLUME_H
#include "fat_image.h"

struct shared_volume {
    rb_u32 first, count;
    rb_u16 step_end;
    rb_fat_plan fat;
};
#include "shared_data_layout.h"
#endif
