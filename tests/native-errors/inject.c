#include <flecs.h>

/* Fail one matching call in At's translation unit. The SDK still uses its
   real functions. Seed a stale error to check that callers clear it first. */
enum operation {
    none, component_init, world_init, entity_new, entity_init, query_init, world_fini,
    system_init, system_rollback
};
static enum operation next_call;
static int next_error;

void fail_native(int operation, int code) {
    ecs_os_api.log_last_error_ = ECS_INVALID_PARAMETER;
    next_call = operation;
    next_error = code;
}

static bool should_fail(enum operation operation) {
    if (next_call != operation) return false;
    next_call = none;
    if (next_error) ecs_os_api.log_last_error_ = next_error;
    return true;
}

ecs_entity_t test_component_init(ecs_world_t *world, const ecs_component_desc_t *desc) {
    if (should_fail(component_init)) return 0;
    return ecs_component_init(world, desc);
}

ecs_world_t *test_init(void) {
    if (should_fail(world_init)) return NULL;
    return ecs_init();
}

ecs_entity_t test_new(ecs_world_t *world) {
    if (should_fail(entity_new)) return 0;
    return ecs_new(world);
}

ecs_entity_t test_entity_init(ecs_world_t *world, const ecs_entity_desc_t *desc) {
    if (should_fail(entity_init)) return 0;
    return ecs_entity_init(world, desc);
}

ecs_query_t *test_query_init(ecs_world_t *world, const ecs_query_desc_t *desc) {
    if (should_fail(query_init)) return NULL;
    return ecs_query_init(world, desc);
}

ecs_entity_t test_system_init(ecs_world_t *world, const ecs_system_desc_t *desc) {
    if (should_fail(system_init)) return 0;
    if (should_fail(system_rollback)) {
        /* Flecs can destroy a partially initialized system before returning. */
        desc->callback_ctx_free(desc->callback_ctx);
        return 0;
    }
    return ecs_system_init(world, desc);
}

int test_fini(ecs_world_t *world) {
    int status = ecs_fini(world);
    if (should_fail(world_fini)) return -1;
    return status;
}
