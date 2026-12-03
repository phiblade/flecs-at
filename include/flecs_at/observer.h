#ifndef FLECS_AT_OBSERVER_H
#define FLECS_AT_OBSERVER_H
#include <flecs.h>
#include <string.h>

/* At native record bindings currently expose scalar members. */
static inline void flecs_at_observer_event(ecs_observer_desc_t *desc, ecs_entity_t event) {
    memset(desc->events, 0, sizeof desc->events);
    desc->events[0] = event;
}
#endif
