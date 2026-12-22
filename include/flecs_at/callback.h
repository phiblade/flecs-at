#ifndef FLECS_AT_CALLBACK_H
#define FLECS_AT_CALLBACK_H

#include <flecs.h>
#include <stdatomic.h>
#include <stdlib.h>
#include <string.h>

/* Return discarded failures to At for normal handler cleanup. The runtime
 * release function has different linkage in whole-program and object builds. */
struct at_exception;
typedef void (*flecs_at_discard_t)(void *);
static inline struct at_exception *flecs_at_forward(void *error) { return error; }
static inline int at_uncaught(const struct at_exception *);
typedef struct at_exception *(*flecs_at_action)(ecs_iter_t *);

/* Convert captures at the C boundary before calling the shared At dispatcher. */
static inline flecs_at_action flecs_at_bind(flecs_at_action action) {
    return action;
}

/* Each binding call owns its first failure. A nested write has its own frame.
 * Progress publishes its frame while Flecs may be running worker stages. */
typedef struct flecs_at_frame {
    const ecs_world_t *world;
    struct at_exception *failure;
    flecs_at_discard_t discard;
    struct flecs_at_frame *outer, *worker_next;
    bool shared;
} flecs_at_frame;

static _Thread_local flecs_at_frame *flecs_at_current;
static flecs_at_frame *flecs_at_workers;
static atomic_flag flecs_at_lock = ATOMIC_FLAG_INIT;

static inline void flecs_at_acquire(void) {
    while (atomic_flag_test_and_set_explicit(&flecs_at_lock, memory_order_acquire)) {}
}
static inline void flecs_at_unlock(void) {
    atomic_flag_clear_explicit(&flecs_at_lock, memory_order_release);
}

static inline void flecs_at_begin(flecs_at_frame *frame, const ecs_world_t *world,
    bool workers, flecs_at_discard_t discard) {
    *frame = (flecs_at_frame){ .world = ecs_get_world(world), .outer = flecs_at_current, .discard = discard };
    flecs_at_current = frame;
    if (workers && ecs_get_stage_count(frame->world) > 1) {
        frame->shared = true;
        flecs_at_acquire();
        frame->worker_next = flecs_at_workers;
        flecs_at_workers = frame;
        flecs_at_unlock();
    }
}

static inline struct at_exception *flecs_at_finish(flecs_at_frame *frame) {
    if (frame->shared) {
        flecs_at_acquire();
        flecs_at_frame **p = &flecs_at_workers;
        while (*p != frame) p = &(*p)->worker_next;
        *p = frame->worker_next;
        flecs_at_unlock();
    }
    flecs_at_current = frame->outer;
    return frame->failure;
}

/* Raw C entry points can dispatch without a binding frame. Give those callers
 * an explicit take operation. The record belongs to the world until teardown. */
typedef struct flecs_at_mailbox {
    const ecs_world_t *world;
    struct at_exception *pending;
    flecs_at_discard_t discard;
    struct flecs_at_mailbox *next;
} flecs_at_mailbox;
static flecs_at_mailbox *flecs_at_worlds;

static inline flecs_at_mailbox **flecs_at_mailbox_for(const ecs_world_t *world) {
    flecs_at_mailbox **p = &flecs_at_worlds;
    while (*p && (*p)->world != world) p = &(*p)->next;
    return p;
}
static inline void flecs_at_detach(ecs_world_t *world, void *ctx) {
    flecs_at_mailbox *box = ctx;
    flecs_at_acquire();
    *flecs_at_mailbox_for(world) = box->next;
    flecs_at_unlock();
    if (box->pending) box->discard(box->pending);
    ecs_os_free(box);
}
static inline bool flecs_at_attach(ecs_world_t *world, flecs_at_discard_t discard) {
    flecs_at_acquire();
    if (*flecs_at_mailbox_for(world)) {
        flecs_at_unlock();
        return true;
    }
    flecs_at_mailbox *box = ecs_os_calloc_t(flecs_at_mailbox);
    if (box) {
        box->world = world;
        box->discard = discard;
        box->next = flecs_at_worlds;
        flecs_at_worlds = box;
    }
    flecs_at_unlock();
    if (box) ecs_atfini(world, flecs_at_detach, box);
    return box != NULL;
}
static inline struct at_exception *flecs_at_take(const ecs_world_t *world) {
    flecs_at_acquire();
    flecs_at_mailbox *box = *flecs_at_mailbox_for(ecs_get_world(world));
    struct at_exception *err = box ? box->pending : NULL;
    if (box) box->pending = NULL;
    flecs_at_unlock();
    return err;
}

static inline flecs_at_frame *flecs_at_local_frame(const ecs_world_t *world) {
    flecs_at_frame *frame = flecs_at_current;
    while (frame && frame->world != world) frame = frame->outer;
    return frame;
}

/* Caller holds the lock while looking up and using a published worker frame. */
static inline flecs_at_frame *flecs_at_worker_frame(const ecs_world_t *world) {
    flecs_at_frame *frame = flecs_at_workers;
    while (frame && frame->world != world) frame = frame->worker_next;
    return frame;
}

static inline void flecs_at_deliver(ecs_iter_t *it, flecs_at_action action) {
    struct at_exception *err = action(it);
    if (!err) return;
    const ecs_world_t *world = ecs_get_world(it->world);
    flecs_at_frame *frame = flecs_at_local_frame(world);
    flecs_at_acquire();
    if (!frame) frame = flecs_at_worker_frame(world);
    struct at_exception **slot = NULL;
    flecs_at_discard_t discard = NULL;
    if (frame) {
        slot = &frame->failure;
        discard = frame->discard;
    } else {
        flecs_at_mailbox *box = *flecs_at_mailbox_for(world);
        if (box) {
            slot = &box->pending;
            discard = box->discard;
        }
    }
    if (slot && !*slot) {
        *slot = err;
        err = NULL;
    }
    flecs_at_unlock();
    /* A raw caller must attach a foreign world before dispatch. A failure
     * without an owner gets the standard At diagnostic. */
    if (!slot) {
        exit(at_uncaught(err));
    } else if (err) discard(err);
}

/* A failed dispatch skips subsequent gameplay updates. Cleanup uses
 * flecs_at_deliver and still runs. Already running workers finish normally. */
static inline void flecs_at_deliver_system(ecs_iter_t *it, flecs_at_action action) {
    const ecs_world_t *world = ecs_get_world(it->world);
    flecs_at_frame *frame = flecs_at_local_frame(world);
    bool failed = false;
    if (frame && !frame->shared) {
        failed = frame->failure != NULL;
    } else if (frame || ecs_get_stage_count(world) > 1) {
        flecs_at_acquire();
        if (!frame) frame = flecs_at_worker_frame(world);
        failed = frame && frame->failure;
        flecs_at_unlock();
    }
    if (!failed) flecs_at_deliver(it, action);
}

/* Flecs owns the callback context once registration succeeds. Flecs may
 * release it during registration (for example, while yielding existing
 * matches), so the installer keeps the allocation alive until init returns. */
typedef struct {
    flecs_at_action action;
    bool installing, released;
} flecs_at_action_ctx;

static inline flecs_at_action_ctx *flecs_at_new_action(
    flecs_at_action action, bool *out_of_memory)
{
    flecs_at_action_ctx *ctx = ecs_os_calloc_t(flecs_at_action_ctx);
    if (!ctx) {
        *out_of_memory = true;
        return NULL;
    }
    ctx->action = action;
    ctx->installing = true;
    return ctx;
}

static inline void flecs_at_free_action(void *ptr) {
    flecs_at_action_ctx *ctx = ptr;
    if (ctx->installing) ctx->released = true;
    else ecs_os_free(ctx);
}

static inline ecs_entity_t flecs_at_finish_install(flecs_at_action_ctx *ctx, ecs_entity_t id) {
    ctx->installing = false;
    if (!id || ctx->released) ecs_os_free(ctx);
    return id;
}

static inline void flecs_at_observer_callback(ecs_iter_t *it) {
    flecs_at_action_ctx *ctx = it->callback_ctx;
    flecs_at_deliver(it, ctx->action);
}

static inline bool flecs_at_callback_available(const ecs_observer_desc_t *desc) {
    return !desc->callback && !desc->callback_ctx && !desc->callback_ctx_free && !desc->run;
}

static inline ecs_entity_t flecs_at_observe(ecs_world_t *world, ecs_entity_t event,
    const ecs_observer_desc_t *desc, flecs_at_action action, bool *out_of_memory)
{
    flecs_at_action_ctx *ctx = flecs_at_new_action(action, out_of_memory);
    if (!ctx) return 0;
    ecs_observer_desc_t copy = *desc;
    memset(copy.events, 0, sizeof copy.events);
    copy.events[0] = event;
    copy.callback = flecs_at_observer_callback;
    copy.callback_ctx = ctx;
    copy.callback_ctx_free = flecs_at_free_action;
    return flecs_at_finish_install(ctx, ecs_observer_init(world, &copy));
}

static inline void flecs_at_system_callback(ecs_iter_t *it) {
    flecs_at_action_ctx *ctx = it->callback_ctx;
    flecs_at_deliver_system(it, ctx->action);
}

static inline bool flecs_at_system_callback_available(const ecs_system_desc_t *desc) {
    return !desc->callback && !desc->callback_ctx && !desc->callback_ctx_free && !desc->run;
}

static inline ecs_entity_t flecs_at_system(ecs_world_t *world,
    const ecs_system_desc_t *desc, flecs_at_action action, bool *out_of_memory)
{
    flecs_at_action_ctx *ctx = flecs_at_new_action(action, out_of_memory);
    if (!ctx) return 0;
    ecs_system_desc_t copy = *desc;
    copy.callback = flecs_at_system_callback;
    copy.callback_ctx = ctx;
    copy.callback_ctx_free = flecs_at_free_action;
    return flecs_at_finish_install(ctx, ecs_system_init(world, &copy));
}
#endif
