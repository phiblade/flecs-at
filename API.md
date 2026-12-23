# Flecs API in At

Import `flecs` to use these functions and types. Each row identifies the underlying operation in the pinned Flecs SDK. The C preconditions for live handles, callback lifetimes, stages, thread affinity, and table locks still apply. Operations marked `!` deliver escaping callback failures to their callers. See [fallible systems](README.md#fallible-systems) and [observer failures](README.md#observer-failures) for the checked and panic contracts. [Native API documentation](https://www.flecs.dev/flecs/group__c.html)

Handles and arrays returned by lookups and iteration borrow Flecs storage. Complete an iterator or release it once with `closeIterator` on early exit. `cursor` and `closeCursor` track that distinction for query iteration. Pass strings returned by the allocating string operations to `freeString` to use Flecs’ configured allocator. Lookup names and symbols are borrowed.

Use [typed systems and queries](README.md#typed-systems-and-queries) to bind component pointers in query order. `each` and `eachWith` register systems, `task` schedules a function without a query, and `queryEach` visits a caller-owned query. The table below covers the underlying native operations.

For components registered under their At names, `findComponent(world, entity, T)?` and `requireComponent(world, entity, T)?` return borrowed `T@` pointers. In an `onEach` callback, `readAs(row, T)` returns `T@` and `writeAs(row, T)` returns `~T@`. The compiler specializes the return type, and the existing registration and access checks select the matching component. Use the descriptor forms for custom Flecs names. [Descriptor access example](tests/src/typed.at)

Size-sensitive component access takes a type argument to derive the native size. Use `setId(world, entity, id, Position, &position)!` with component or pair IDs. The caller must supply storage of that type. `field` and `fieldAt` yield a borrowed read-only pointer. Use `mutableField`, `mutableBaseField`, or `mutableFieldAt` for writable storage. `requireColumn` also requires the column to be present and owned by the matched entity. A derived component has the stride reported by `fieldStride`. An initialized `QueryCursor` owns its iterator and should not be copied after iteration starts.

`?` marks a checked call in the table. A native operation with no failure return retains its C preconditions. Failure results from descriptor setup use the existing checked diagnostic types when Flecs supplies a recognized code. Other failures carry the operation name in `OperationFailed`. Its code is zero when the binding has no fresh diagnostic it can safely attribute to this call.

| Native operation | At name | Result or ownership |
| --- | --- | --- |
| `ecs_add_id` | `add!` | Validates the entity and returns its ID after the mutation. |
| `ecs_add_path_w_sep` | `addPath?` | Entity ID. Zero can also designate the root. |
| `ecs_atfini` | `onWorldClose` | Performs the operation. |
| `ecs_auto_override_id` | `autoOverride` | Performs the operation. |
| `ecs_base_field_w_size` | `baseField?` | Borrowed base field or null if unset. Use `fieldStride` between elements. |
| `ecs_bulk_init` | `bulkInit?` | Borrowed ID array. Zero entities yields a null pointer. |
| `ecs_bulk_new_w_id` | `bulkEntitiesWithId?` | Borrowed ID array. Zero entities yields a null pointer. |
| `ecs_children` | `children` | An iterator that iterates all children of the parent. |
| `ecs_children_next` | `childrenNext` | True if the iterator has more results, false if not. |
| `ecs_children_w_rel` | `childrenWithRel` | An iterator that iterates all children of the parent. |
| `ecs_clear` | `clear!` | Performs the operation. |
| `ecs_clone` | `clone?` | The destination entity. |
| `ecs_component_init` | `componentFromDesc?` | A handle to the new or existing component, or 0 if failed. |
| `ecs_count_id` | `countWith` | The number of entities that have the ID. |
| `ecs_delete` | `delete!` | Performs the operation. |
| `ecs_delete_empty_tables` | `deleteEmptyTables` | The index + 1 of the table where the function stopped, or 0 if the function scanned all tables. The return value can be used as the offset for the next call. |
| `ecs_delete_with` | `deleteWith!` | Performs the operation. |
| `ecs_dim` | `dim` | Performs the operation. |
| `ecs_each_id` | `eachId` | An iterator that iterates all entities with the (component) ID. |
| `ecs_each_next` | `eachNext` | True if the iterator has more results, false if not. |
| `ecs_emit` | `emit!` | Performs the operation. |
| `ecs_emplace_id` | `emplaceId?` | Returns `Emplaced` with borrowed storage and `isNew`. Initialize new storage. |
| `ecs_enable` | `enable` | Performs the operation. |
| `ecs_enable_id` | `enableId` | Performs the operation. |
| `ecs_enqueue` | `enqueue!` | Performs the operation. |
| `ecs_ensure_id` | `ensureId?` | Borrowed mutable component storage. |
| `ecs_entity_init` | `entityFromDesc?` | A handle to the new or existing entity, or 0 if failed. |
| `ecs_entity_str` | `entityString?` | Owned string. Release with `freeString`. |
| `ecs_exclusive_access_begin` | `exclusiveAccessBegin` | Performs the operation. |
| `ecs_exclusive_access_end` | `exclusiveAccessEnd` | Performs the operation. |
| `ecs_exists` | `exists` | True if the entity exists, false if the entity does not exist. |
| `ecs_field_at_w_size` | `fieldAt?` | Borrowed sparse field for one row, or null if unset. |
| `ecs_field_column` | `fieldColumn` | The index of the matched column, -1 if not matched. |
| `ecs_field_id` | `fieldId` | The ID matched for the field. |
| `ecs_field_is_readonly` | `fieldIsReadonly` | Whether the field is read-only. |
| `ecs_field_is_self` | `fieldIsSelf` | Whether the field is matched on self. |
| `ecs_field_is_set` | `fieldIsSet` | Whether the field is set. |
| `ecs_field_is_writeonly` | `fieldIsWriteonly` | Whether the field is write-only. |
| `ecs_field_size` | `fieldSize` | The type size for the field. |
| `ecs_field_src` | `fieldSrc` | The source for the field. |
| `ecs_field_stride` | `fieldStride` | The storage stride for the field. |
| `ecs_field_w_size` | `field?` | Borrowed dense field or null if unset. |
| `ecs_fini` | `close!` | Closes the world. Nonzero native exit status throws. |
| `ecs_frame_begin` | `frameBegin` | The provided delta_time, or measured time if 0 was provided. |
| `ecs_frame_end` | `frameEnd!` | Performs the operation. |
| `ecs_get_alive` | `aliveId` | The alive entity ID if there is one, or 0 if the ID is not alive. |
| `ecs_get_binding_ctx` | `bindingContext` | The context set with ecs_set_binding_ctx(). If no context was set, the function returns NULL. |
| `ecs_get_build_info` | `getBuildInfo` | A struct with information about the current Flecs build. |
| `ecs_get_ctx` | `context` | The context set with ecs_set_ctx(). If no context was set, the function returns NULL. |
| `ecs_get_depth` | `getDepth` | The depth of the entity in the tree. |
| `ecs_get_entities` | `getEntities` | Struct with entity ID array. |
| `ecs_get_entity` | `getEntity` | The entity associated with the poly object. |
| `ecs_get_hooks_id` | `getHooksId` | The hooks for the component, or NULL if not registered. |
| `ecs_get_id` | `getId?` | Borrowed component data or null when absent. Use has for tags. |
| `ecs_get_lookup_path` | `getLookupPath` | The current lookup path. |
| `ecs_get_max_id` | `getMaxId` | The largest issued entity ID. |
| `ecs_get_mut_id` | `getMutableId` | The component pointer, NULL if the entity does not have the component. |
| `ecs_get_name` | `name` | The name of the entity, NULL if the entity has no name. |
| `ecs_get_ordered_children` | `getOrderedChildren` | The array with child entities. |
| `ecs_get_parent` | `parent` | The parent of the entity, 0 if the entity has no parent. |
| `ecs_get_path_w_sep` | `entityPath?` | Owned string. Release with `freeString`. |
| `ecs_get_path_w_sep_buf` | `appendEntityPath` | Performs the operation. |
| `ecs_get_pipeline` | `getPipeline` | The current pipeline. |
| `ecs_get_scope` | `getScope` | The current scope. |
| `ecs_get_sparse_id` | `getSparseId?` | Borrowed sparse component storage, or null when absent. |
| `ecs_get_stage` | `getStage?` | Borrowed stage. Invalid indices throw. |
| `ecs_get_stage_count` | `getStageCount` | The number of stages used for threading. |
| `ecs_get_symbol` | `symbol` | The symbol of the entity, NULL if the entity has no symbol. |
| `ecs_get_table` | `getTable` | The table of the entity, NULL if the entity has no components or tags. |
| `ecs_get_target` | `target` | Target ID at the specified index, or zero if there is no target. |
| `ecs_get_target_for_id` | `getTargetForId` | The entity for which the target has been found. |
| `ecs_get_type` | `getType` | The type of the entity, NULL if the entity has no components. |
| `ecs_get_type_info` | `typeInfo` | Borrowed type information, or null for a tag or unknown ID. |
| `ecs_get_typeid` | `typeId` | The type of the component. |
| `ecs_get_version` | `getVersion` | The generation of the entity. |
| `ecs_get_world` | `worldOf` | The world. |
| `ecs_get_world_info` | `getWorldInfo` | A pointer to the world info. Valid for as long as the world exists. |
| `ecs_has_id` | `has` | True if the entity has the component, false if not. |
| `ecs_id_flag_str` | `idFlagString` | The ID flag string, or NULL if no valid ID is provided. |
| `ecs_id_from_str` | `parseId?` | Parsed ID. Invalid text throws. |
| `ecs_id_get_flags` | `idGetFlags` | The flags associated with the ID, or 0 if the ID is not in use. |
| `ecs_id_in_use` | `idInUse` | Whether the component is in use. |
| `ecs_id_is_any` | `idIsAny` | Whether the ID contains the Any wildcard. |
| `ecs_id_is_pair` | `idIsPair` | True if the component is a pair. |
| `ecs_id_is_tag` | `idIsTag` | Whether the provided ID is a tag. |
| `ecs_id_is_valid` | `idIsValid` | True if the ID is valid. |
| `ecs_id_is_wildcard` | `idIsWildcard` | True if the component is a wildcard or a pair containing a wildcard. |
| `ecs_id_match` | `idMatch` | Whether the ID matches the pattern. |
| `ecs_id_str` | `idString?` | Owned string. Release with `freeString`. |
| `ecs_id_str_buf` | `appendIdString` | Performs the operation. |
| `ecs_init` | `world?` | Owned world. Release with `close`. |
| `ecs_init_w_args` | `worldWithArgs?` | Owned world. Release with `close`. |
| `ecs_insert_w_values` | `insertValues?` | A handle to the new entity, or 0 if failed. |
| `ecs_is_alive` | `isAlive` | True if the entity is alive, false if the entity is not alive. |
| `ecs_is_enabled_id` | `isEnabledId` | True if the component is enabled, otherwise false. |
| `ecs_is_fini` | `isFini` | True if being deleted, false if not. |
| `ecs_is_stage` | `isStage` | True if stage, false if world. |
| `ecs_is_valid` | `isValid` | True if the entity is valid, false if the entity is not valid. |
| `ecs_iter_changed` | `iterChanged` | True if the result changed, false if it didn't. |
| `ecs_iter_count` | `countEntities` | The number of matched entities. |
| `ecs_iter_fini` | `closeIterator` | Release an iterator on early exit only. |
| `ecs_iter_first` | `firstEntity` | The first matching entity, or 0 if no entities were matched. |
| `ecs_iter_get_group` | `iterGetGroup` | The group ID of the currently iterated result. |
| `ecs_iter_get_var` | `variable` | The variable value. |
| `ecs_iter_get_var_as_range` | `variableRange` | The variable value. |
| `ecs_iter_get_var_as_table` | `variableTable` | The variable value. |
| `ecs_iter_get_var_count` | `variableCount` | The number of variables. |
| `ecs_iter_get_var_name` | `iterGetVarName` | The variable name. |
| `ecs_iter_get_vars` | `iterGetVars` | The variable array (if any). |
| `ecs_iter_is_true` | `iteratorHasAny` | True if the iterator returns at least one result. |
| `ecs_iter_next` | `iterNext` | True if iterator has more results, false if not. |
| `ecs_iter_set_group` | `iterSetGroup` | Performs the operation. |
| `ecs_iter_set_var` | `iterSetVar` | Performs the operation. |
| `ecs_iter_set_var_as_range` | `iterSetVarAsRange` | Performs the operation. |
| `ecs_iter_set_var_as_table` | `iterSetVarAsTable` | Performs the operation. |
| `ecs_iter_skip` | `iterSkip` | Performs the operation. |
| `ecs_iter_var_is_constrained` | `iterVarIsConstrained` | Whether the variable is constrained to a specified value. |
| `ecs_log_last_error` | `takeLastError` | Consumes the last diagnostic code. Zero means none. |
| `ecs_lookup` | `lookup` | The entity with the specified path, or 0 if no entity was found. |
| `ecs_lookup_child` | `lookupChild` | The entity with the specified name, or 0 if no entity was found. |
| `ecs_lookup_path_w_sep` | `lookupPath` | The entity if found, else 0. |
| `ecs_lookup_symbol` | `lookupSymbol` | The entity if found, else 0. |
| `ecs_make_alive` | `makeAlive` | Performs the operation. |
| `ecs_make_alive_id` | `makeAliveId` | Performs the operation. |
| `ecs_make_pair` | `pair` | A pair ID. |
| `ecs_measure_frame_time` | `measureFrameTime` | Performs the operation. |
| `ecs_measure_system_time` | `measureSystemTime` | Performs the operation. |
| `ecs_merge` | `merge!` | Performs the operation. |
| `ecs_mini` | `minimalWorld?` | Owned world. Release with `close`. |
| `ecs_modified_id` | `modifiedId!` | Performs the operation. |
| `ecs_new` | `entity?` | New entity ID. |
| `ecs_new_from_path_w_sep` | `entityFromPath?` | New or existing entity ID. Zero can also designate the root. |
| `ecs_new_low_id` | `newLowId?` | The new component ID. |
| `ecs_new_w_id` | `entityWithId?` | The new entity. |
| `ecs_new_w_parent` | `entityWithParent?` | A new or existing child entity. |
| `ecs_new_w_table` | `entityWithTable?` | The new entity. |
| `ecs_observer_get` | `observerGet` | Borrowed observer pointer or null. |
| `ecs_observer_init` | `observerFromDesc?` | The observer, or 0 if the operation failed. |
| `ecs_observer_update` | `observerUpdate?` | The observer entity, or 0 if the operation failed. |
| `ecs_owns_id` | `owns` | True if the entity has the component, false if not. |
| `ecs_page_iter` | `pageIter` | A page iterator. |
| `ecs_page_next` | `pageNext` | True if the iterator has more results, false if not. |
| `ecs_pipeline_init` | `pipelineFromDesc?` | The pipeline, 0 if failed. |
| `ecs_pipeline_update` | `pipelineUpdate?` | The pipeline entity, or 0 if the operation failed. |
| `ecs_progress` | `progress!` | False on a normal quit request. |
| `ecs_query_args_parse` | `parseQueryArgs?` | Borrowed pointer to the remaining input. Malformed input throws. |
| `ecs_query_changed` | `queryChanged` | True if entities changed, otherwise false. |
| `ecs_query_count` | `queryCount` | The number of matched entities. |
| `ecs_query_find_var` | `findVar` | Variable index, or -1. Use `requireVar` to throw on absence. |
| `ecs_query_fini` | `closeQuery` | Performs the operation. |
| `ecs_query_get` | `queryGet` | Borrowed query pointer or null. |
| `ecs_query_get_cache_query` | `queryGetCacheQuery` | The query used to populate the cache, NULL if query is not cached. |
| `ecs_query_get_group_ctx` | `queryGroupContext` | The group context, NULL if the group doesn't exist. |
| `ecs_query_get_group_info` | `queryGroupInfo` | The group info, NULL if the group doesn't exist. |
| `ecs_query_get_groups` | `queryGetGroups` | Borrowed group map or null. |
| `ecs_query_has` | `queryHas` | True if entity matches the query, false if not. |
| `ecs_query_has_range` | `queryHasRange` | True if range matches the query, false if not. |
| `ecs_query_has_table` | `queryHasTable` | True if table matches the query, false if not. |
| `ecs_query_init` | `queryFromDesc?` | Owned query. Release with `closeQuery`. |
| `ecs_query_is_true` | `queryHasAny` | True if query matches anything, false if not. |
| `ecs_query_iter` | `iterate` | An iterator. |
| `ecs_query_match_count` | `queryMatchCount` | The number of match events that happened. |
| `ecs_query_next` | `next` | False when the iterator is exhausted and has released its resources. |
| `ecs_query_plan` | `queryPlan?` | Owned string, possibly null for empty output. Release with `freeString`. |
| `ecs_query_plan_w_profile` | `queryPlanWithProfile?` | Owned string, possibly null for empty output. Release with `freeString`. |
| `ecs_query_plans` | `queryPlans?` | Owned string, possibly null for empty output. Release with `freeString`. |
| `ecs_query_str` | `queryString?` | Owned string, possibly null for empty output. Release with `freeString`. |
| `ecs_query_update` | `queryUpdate?` | The new query, or NULL if the operation failed. |
| `ecs_query_var_is_entity` | `queryVarIsEntity` | Whether the variable is an entity variable. |
| `ecs_query_var_name` | `queryVarName` | The variable name. |
| `ecs_quit` | `quit` | Performs the operation. |
| `ecs_readonly_begin` | `beginReadonly` | Previous read-only state. |
| `ecs_readonly_end` | `endReadonly!` | Performs the operation. |
| `ecs_ref_from_ptr` | `refFromPtr` | The reference. |
| `ecs_ref_get_id` | `refGetId` | Borrowed component pointer, or null when absent. |
| `ecs_ref_init_id` | `refInitId` | Component reference by value. |
| `ecs_ref_modified_id` | `refModifiedId` | Performs the operation. |
| `ecs_ref_update` | `refUpdate` | Updates a reference in place. |
| `ecs_remove_all` | `removeAll!` | Performs the operation. |
| `ecs_remove_id` | `remove!` | Validates the entity and returns its ID after the mutation. |
| `ecs_reset_clock` | `resetClock` | Performs the operation. |
| `ecs_run` | `run!` | Interrupting entity ID, or zero on normal completion. |
| `ecs_run_aperiodic` | `runAperiodic` | Performs the operation. |
| `ecs_run_pipeline` | `runPipeline!` | Performs the operation. |
| `ecs_run_post_frame` | `runPostFrame` | Performs the operation. |
| `ecs_run_worker` | `runWorker!` | Interrupting entity ID, or zero on normal completion. |
| `ecs_search` | `search` | The index of the ID in the table type. |
| `ecs_search_offset` | `searchOffset` | The index of the ID in the table type. |
| `ecs_search_relation` | `searchRelation` | The index of the component in the table type. |
| `ecs_search_relation_for_entity` | `searchRelationForEntity` | The index of the component ID in the entity's type, or -1 if not found. |
| `ecs_set_alias` | `setAlias` | Performs the operation. |
| `ecs_set_binding_ctx` | `setBindingContext` | Performs the operation. |
| `ecs_set_child_order` | `setChildOrder` | Performs the operation. |
| `ecs_set_ctx` | `setContext` | Performs the operation. |
| `ecs_set_hooks_id` | `setHooksId` | Performs the operation. |
| `ecs_set_id` | `setId!` | Copies the value and returns the entity. Checks liveness and size/alignment. |
| `ecs_set_lookup_path` | `setLookupPath` | The current lookup path array. |
| `ecs_set_name` | `setName?` | The provided entity, or a new entity if 0 was provided. |
| `ecs_set_name_prefix` | `setNamePrefix` | The previous prefix. |
| `ecs_set_pipeline` | `setPipeline` | Performs the operation. |
| `ecs_set_scope` | `setScope` | The previous scope. |
| `ecs_set_stage_count` | `setStageCount` | Performs the operation. |
| `ecs_set_symbol` | `setSymbol?` | The provided entity, or a new entity if 0 was provided. |
| `ecs_set_target_fps` | `setTargetFps` | Performs the operation. |
| `ecs_set_task_threads` | `setTaskThreads` | Performs the operation. |
| `ecs_set_threads` | `setThreads` | Performs the operation. |
| `ecs_set_time_scale` | `setTimeScale` | Performs the operation. |
| `ecs_set_version` | `setVersion` | Performs the operation. |
| `ecs_should_quit` | `shouldQuit` | Whether a quit has been requested. |
| `ecs_shrink` | `shrink` | Performs the operation. |
| `ecs_stage_free` | `closeStage` | Performs the operation. |
| `ecs_stage_get_id` | `stageGetId` | The stage ID. |
| `ecs_stage_is_readonly` | `stageIsReadonly` | True if the world or stage is readonly. |
| `ecs_stage_new` | `newStage?` | Owned stage. Release with `closeStage`. |
| `ecs_strip_generation` | `stripGeneration` | The entity ID without the generation count. |
| `ecs_system_get` | `systemGet` | Borrowed system pointer or null. |
| `ecs_system_init` | `systemFromDesc?` | The system entity. Use `flecs.system(world, &desc, action)!` to register a throwing `CallbackAction`. |
| `ecs_system_set_group` | `systemSetGroup` | Performs the operation. |
| `ecs_system_update` | `systemUpdate?` | The system entity, or 0 if the operation failed. |
| `ecs_table_add_id` | `tableAddId?` | The resulting table. |
| `ecs_table_clear_entities` | `tableClearEntities!` | Performs the operation. |
| `ecs_table_column_count` | `tableColumnCount` | The number of columns in the table. |
| `ecs_table_column_to_type_index` | `tableColumnToTypeIndex` | The index in the table type. |
| `ecs_table_count` | `tableCount` | The number of entities in the table. |
| `ecs_table_entities` | `tableEntities` | The array with entity IDs for the table. |
| `ecs_table_find` | `tableFind?` | The table with the specified (component) IDs. |
| `ecs_table_get_column` | `tableGetColumn` | The component array, or NULL if the index is not a component. |
| `ecs_table_get_column_index` | `tableGetColumnIndex` | The column index of the component ID, or -1 if not found or not a component. |
| `ecs_table_get_column_size` | `tableGetColumnSize` | The component size, or 0 if the index is not a component. |
| `ecs_table_get_depth` | `tableGetDepth` | The depth of the table in the tree. |
| `ecs_table_get_id` | `tableGetId` | The component array, or NULL if the component is not found. |
| `ecs_table_get_target` | `tableGetTarget` | The requested relationship target. |
| `ecs_table_get_type` | `tableGetType` | The type of the table. |
| `ecs_table_get_type_index` | `tableGetTypeIndex` | The index of the component in the table type, or -1 if not found. |
| `ecs_table_has_flags` | `tableHasFlags` | Whether the specified flags are set for the table. |
| `ecs_table_has_id` | `tableHasId` | True if the table has the component ID, false if the table doesn't. |
| `ecs_table_has_traversable` | `tableHasTraversable` | Whether the table has traversable entities. |
| `ecs_table_is_locked` | `tableIsLocked` | True if the table is locked, false if not (or if table is NULL). |
| `ecs_table_lock` | `tableLock` | Performs the operation. |
| `ecs_table_remove_id` | `tableRemoveId?` | The resulting table. |
| `ecs_table_size` | `tableSize` | The number of allocated elements in the table. |
| `ecs_table_str` | `tableString?` | Owned string, possibly null for empty output. Release with `freeString`. |
| `ecs_table_swap_rows` | `tableSwapRows` | Performs the operation. |
| `ecs_table_type_to_column_index` | `tableTypeToColumnIndex` | The index in the table column array. |
| `ecs_table_unlock` | `tableUnlock` | Performs the operation. |
| `ecs_term_is_initialized` | `termIsInitialized` | True when set, false when not set. |
| `ecs_term_match_0` | `termMatch0` | True if the term has a 0 source, false if not. |
| `ecs_term_match_this` | `termMatchThis` | True if the term matches $this, false if not. |
| `ecs_term_ref_is_set` | `termRefIsSet` | True when set, false when not set. |
| `ecs_term_str` | `termString?` | Owned string. Release with `freeString`. |
| `ecs_type_str` | `typeString?` | Owned string, possibly null for empty output. Release with `freeString`. |
| `ecs_using_task_threads` | `usingTaskThreads` | Whether the world is using task threads. |
| `ecs_worker_iter` | `workerIter` | A worker iterator. |
| `ecs_worker_next` | `workerNext` | True if the iterator has more results, false if not. |
| `ecs_world_get_flags` | `worldGetFlags` | Flags set on the world. |
