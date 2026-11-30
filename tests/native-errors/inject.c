#include <flecs.h>

/* The At translation unit substitutes this function for ecs_component_init.
   The SDK and this file still use the real implementation. */
static int next_error;
static bool fail_next;

void fail_registration(int code) {
    ecs_os_api.log_last_error_ = ECS_INVALID_PARAMETER;
    next_error = code;
    fail_next = true;
}

ecs_entity_t test_component_init(ecs_world_t *world, const ecs_component_desc_t *desc) {
    if (!fail_next) return ecs_component_init(world, desc);
    fail_next = false;
    if (next_error) ecs_os_api.log_last_error_ = next_error;
    return 0;
}
