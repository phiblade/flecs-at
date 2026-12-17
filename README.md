# flecs-at

An alpha At binding for Flecs. A system can borrow components by their At types, and an entity can receive several component values in a single call.

```text
import * as flecs from "flecs"

struct Position:
    x: ~CFloat
    y: ~CFloat
struct Velocity:
    x: CFloat
    y: CFloat

position := flecs.component(Position)
velocity := flecs.component(Velocity)

move := (row: flecs.Row@): Void =>
    p := flecs.writeAs(row, Position)
    v := flecs.readAs(row, Velocity)
    @p.x += @v.x * @row.dt
    @p.y += @v.y * @row.dt
```

Register the descriptions in a world, then pass the function to `onEach`. The terms select entities with both components. Each call to `move` receives the current entity and frame delta. The callback looks up fields by component, so changing term order preserves its behavior.

```text
world := flecs.world()?
flecs.register(world, position)?
flecs.register(world, velocity)?
terms := [flecs.inOut(position), flecs.input(velocity)]
system := flecs.onEach(world, "Move", terms, 2, move)?
```

The example creates an entity at `(10, 20)`, sets its velocity to `(4, -2)`, advances half a second, and checks for `(12, 19)`. [Setup](examples/movement/src/main.at) · [Callback](examples/movement/src/movement.at)

## Run it

The tested toolchain uses At `127dfd3` (`atc` and `pat`) and ap `78e72f0`. Install the default Flecs SDK from the revision below and put its `flecs.pc` on the pkg-config search path. `ap build` picks up the compiler and linker flags through the package manifest. [At compiler revision](https://github.com/phiblade/at/commit/127dfd397d0d3a2a66450ad68ce8b03881770263) · [Tested Flecs revision](https://github.com/SanderMertens/flecs/tree/7d1bc7d80df5a5ac73a773c5dad87226903aa3f9)

Run `git config --local core.hooksPath .githooks` once in your clone to enable the pre-commit hook. It runs `pat` on fully staged At files and checks the staged version of partially staged files. Keep `pat` on your path. Run `pat src examples tests` to format the full tree.

From this checkout, build and run the example or the integration checks. The native-error fixture also checks the error-code mapping, stale diagnostics, and retry after failure.

```sh
(cd examples/movement && ap build --release && ./bin/main)
tests/run.sh
tests/native-errors/run.sh
```

Add the binding to an At project with the package manager. Alias the dependency as `flecs` and use `import * as flecs from "flecs"` in each file that needs it. Commit the resulting `ap.yml` and `ap.lock`. Run `ap install` to restore the pinned binding on another machine.

```sh
ap add phiblade/flecs-at --as flecs
ap build
```

## Borrow and update components

```text
flecs.setAll(world, actor, {Position{10, 20}, Velocity{4, -2}})!
p := flecs.requireComponent(world, actor, Position)?
if v := flecs.findComponent(world, actor, Velocity)?:
    drawVelocity(@p.x, @p.y, @v.x, @v.y)
```

`Position` selects both the registered component name and the immutable pointer type. An optional lookup returns null for absence. A required lookup throws `MissingComponent`. A dead entity or incompatible registered layout raises a checked error in either call. Treat the pointer as borrowed until a structural change, deletion, or world teardown. In a row callback, `readAs` and `writeAs` borrow only for that invocation. They return null for a missing term, and `writeAs` also returns null for an input-only term. Explicit `Component` descriptors still support custom registration names.

## API coverage

The generator covers all 229 `ecs_*` functions declared directly in the pinned `flecs.h`, all 25 in its system, pipeline, and frame headers, and `ecs_log_last_error`. All 255 have a documented public At operation. Four additional native functions support reflected records, vectors, and their storage. The monitor helper configures the REST and Stats addons. [Native-to-At contract table](API.md) · [Generator](generate.py)

General JSON serialization, scripting, HTTP, timers, the full meta cursor API, and arbitrary OS hooks are outside this alpha. The 32-term `onEach` convenience API covers required, owned, dense fields. Use a Flecs expression and cursor for relationships, optional terms, and more complex queries. [Iterator contracts](src/access.at)

## Contracts

- `world()?` opens a world. Release it with `*: flecs.close(world)!` on the call that uses it. `progress(world, dt)!` returns false when the world requests a normal quit.
- `entity(world)?` creates an entity. `named(world, name)?` finds or creates an entity in the current Flecs scope, so repeating the same name returns the same ID.
- `query(world, expr)?` compiles a Flecs query expression. Release the query with `closeQuery(query)`. `requireVar(query, name)?` returns the variable index, including zero, or throws `MissingQueryVariable`. A valid query can match zero entities.
- `component(T)` builds the descriptor from an At type’s declared name, size and alignment. Use an explicit `Component` descriptor to choose a different Flecs name.
- `register(world, component)` returns a world-local entity ID. Repeated registration with the same root name, size, and alignment returns the same ID. A conflicting layout throws `ComponentSizeMismatch` or `ComponentAlignmentMismatch`, with the registered and requested values. The same description can be registered independently in another world.
- `set(world, entity, component, &value)!` copies the value into Flecs and returns the entity ID. A missing registration throws `ComponentNotRegistered`. `get` returns a borrowed read-only pointer, or null when the component is absent. `require` returns the same pointer and throws `MissingComponent` with the entity ID and component name when it is absent. All three operations throw on a dead entity or an incompatible component description. Supply the At type used to define the component. The caller is responsible for the safety of the source pointer and casts.
- `onEach(world, name, terms, count, action)` installs an update system and returns its entity ID. A name collision throws `RegistrationNameInUse` and invalid terms throw `InvalidSystemTerms`. It accepts distinct, required, dense components owned by each matching entity. Names use root-level ASCII identifiers. The row API supports up to 32 terms within the SDK's configured limit. Create systems during world setup. Flecs releases the callback context when the system is deleted or the world closes.
- `read(row, component)` borrows the current entity's component. `write` also requires an `inOut` term. A missing field, mismatched layout, or denied write returns null. Row and field pointers are valid only during the callback. The row callback has a nonthrowing contract.
- Pass component values together with `flecs.setAll(world, actor, {position, velocity})!`. Register them under their declared type names. Writes happen in field order. If a write fails, the earlier writes remain in the world.
- For relationships use `pair`, `add`, `has`, `target`, `getId`, and `setId`. For batch queries use `cursor`, `advance`, and `requireColumn`. All 255 generated operations have public At names. Native descriptors expose the members supported by the header binding. Fixed-array members, including an observer descriptor’s event array, still require a native producer. [Complete At API and contracts](API.md) · [C ABI](src/raw.at)

Validation and native error codes raise checked exceptions. A dispatching operation can also propagate a callback panic. The binding checks known conflicts before invoking C. Errors that identify a component or system by name carry up to 63 bytes of that name in `name.bytes`. The copy stays NUL-terminated and valid after cleanup.

Register during single-threaded world setup. Flecs shares its last logged error across worlds. On the setup thread, the binding clears it before a fallible native creation or close and reads it immediately on failure. Worker stages skip the shared diagnostic slot. Known native parameter, operation, name, and memory errors become specific exceptions. Other failures carry the original code in `RegistrationFailed`, `WorldCreationFailed`, `WorldCloseFailed`, `EntityCreationFailed`, or `QueryCreationFailed`. A zero code means no diagnostic was available. `WorldCloseFailed` also carries the native return status. Flecs failures that abort inside C cannot be caught after the call.

## Regenerate the raw declarations

The checked-in binding builds without Python. Regeneration uses libclang, matching Python `clang` bindings, and the pinned Flecs source checkout. Keep `pat` on PATH so raw declarations are formatted consistently.

```sh
python3 -m pip install clang==19.1.7
python3 generate.py /path/to/flecs
python3 generate.py /path/to/flecs --check
```

Use `LIBCLANG_FILE` to select the shared library and repeat `--clang-arg` for any required target include paths. The generated Flecs declarations carry the [upstream MIT notice](FLECS-LICENSE).

### Reflected components

Import the reflection helpers with `import * as schema from "flecs/schema"`. Use `schema.define(world, T, defaults, onRemove)?` to register a component with optional defaults and a removal hook. Flecs copies the defaults into each new instance and borrows the default pointer for the world's lifetime. Pass zero for zero-initialization or an unused hook. Inside the callback, `schema.removedValues(it, T)` borrows the batch being removed.

Register members in field order with `schema.member(world, id, name, kind, count)?`. Use zero for a scalar and the element count for a fixed array. `schema.vector(world, name, kind)?` describes an owned `flecs.Vector` field so Flecs can copy and destroy its elements.

Use `onEvent(world, event, &desc)?` to register a single-event observer. Build with an ap release or checkout that supports package `include/` directories. Direct compiler invocations need `--cc-arg -I/path/to/flecs-at/include`.

Call `flecs.enableMonitor(world)?` during startup to collect Flecs statistics and serve the read-only Explorer API on loopback port 27750. The native Flecs build needs its Stats and REST addons. The world services requests as it progresses and closes the server on shutdown.

## Fallible systems

Pass a single throwing action to `onFallibleSystem(world, &desc, action)!`. It returns the system entity. For example, given a registered `Lifetime` component with a writable `seconds` field, this system counts down once per frame.

```text
import * as flecs from "flecs"

tick := (it: ~flecs.Iterator@): Void throws flecs.CallbackPanic!, flecs.CallbackFailed =>
    data := flecs.mutableField(it, Lifetime, 0) ?: _: flecs.CallbackFailed({"read lifetime"})
    timers := ~Lifetime@(data)
    for i from 0 to @it.count:
        timers[i].seconds -= @it.delta_time

desc: flecs.SystemDesc := {
    entity = flecs.named(world, "TickTimers")?,
    phase = flecs.OnUpdate,
    query = {expr = "[inout] Lifetime"}
}
system := flecs.onFallibleSystem(world, &desc, tick)!
```

Leave the descriptor’s callback empty. The binding copies the descriptor and stores the action separately from your `ctx` and `ctx_free`. Flecs releases the action when you delete the system or close the world. A conflicting callback raises `InvalidArgument`. An entity that already has a system raises `InvalidOperation`.

The action runs once per matching batch. A checked failure or panic reaches `progress(world, dt)!` with its cause intact. Later fallible systems skip that frame. The next call starts fresh. Worker actions already in flight can finish.

For an existing native callback, `deliverSystem(it, action)` provides the same behavior. Cleanup systems that must run after a failure can keep using `systemFromDesc` with a callback that calls `deliverCallback(it, action)`.

## Observer failures

Register an At observer that can fail with `onFallibleEvent`. Its action may handle a problem locally or wrap it as `CallbackFailed` or `CallbackPanic!`. The wrapper keeps the original exception as its cause. Use a string literal for the operation so it stays valid after the callback returns.

```text
import * as flecs from "flecs"

buildBody := (it: ~flecs.Iterator@): Void throws flecs.CallbackPanic!, flecs.CallbackFailed =>
    build(it) !:
        InvalidShape: flecs.CallbackFailed({"build body"})
        PhysicsFault: flecs.CallbackPanic({"build body"})

desc: flecs.ObserverDesc := {query = {expr = "Body"}, ctx = state}
flecs.onFallibleEvent(world, flecs.OnSet, &desc, buildBody)!
```

The binding supplies the C callback and preserves your descriptor’s `ctx`. For a native iterator callback you already own, `deliverCallback(it, action)` uses the same delivery mechanism. An immediate `set(...)!` delivers the first failure from that write. A queued write delivers it at the flush, for example `endReadonly(world)!` or `progress(world, dt)!`. Component writes can already have taken effect when the caller handles the failure. Nested calls have their own failure scope.

The [API table](API.md) marks the operations that collect callback failures with `!`. For a raw or unmarked operation that may run your observer, call `takeCallbackFailure(world)!` immediately afterward. Worlds opened through the binding support this automatically. Call `attachCallbacks(world)?` once during setup for a world supplied by a native host. Drain pending failures before raw world teardown.
