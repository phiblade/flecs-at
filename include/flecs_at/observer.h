#ifndef FLECS_AT_OBSERVER_H
#define FLECS_AT_OBSERVER_H
#include <flecs.h>

/* At native record bindings currently expose scalar members. */
static inline void flecs_at_observer_event(ecs_observer_desc_t *desc, ecs_entity_t event) {
    desc->events[0] = event;
}
#endif
