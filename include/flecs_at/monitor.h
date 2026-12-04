#ifndef FLECS_AT_MONITOR_H
#define FLECS_AT_MONITOR_H
#include <flecs.h>

/* Flecs owns the address string and the server for the lifetime of the world. */
static inline bool flecs_at_monitor(ecs_world_t *world) {
#if defined(FLECS_REST) && defined(FLECS_STATS)
    ECS_IMPORT(world, FlecsStats);
    ECS_IMPORT(world, FlecsRest);
    EcsRest *rest = ecs_singleton_ensure(world, EcsRest);
    if (!rest->impl) {
        ecs_os_free(rest->ipaddr);
        rest->ipaddr = ecs_os_strdup("127.0.0.1");
        rest->readonly = true;
        ecs_singleton_modified(world, EcsRest);
    }
    return ecs_singleton_get(world, EcsRest)->impl != NULL;
#else
    (void)world;
    return false;
#endif
}
#endif
