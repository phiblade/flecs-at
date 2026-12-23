"""Generate the direct At API from a Flecs source checkout using libclang."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from clang import cindex as c


# These native records expose the fields used to describe a system and iterate
# dense component batches. C owns every byte of their layout, including fields
# omitted here. Other records are opaque when they occur behind pointers.
FIELDS = {
    'ecs_bulk_desc_t': 'entities count table',
    'ecs_delete_empty_tables_desc_t': 'clear_generation delete_generation time_budget_seconds offset',
    'ecs_event_desc_t': 'event entity ids offset count param const_param',
    'ecs_observer_desc_t': 'entity query yield_existing global_observer callback ctx ctx_free',
    'ecs_pipeline_desc_t': 'entity query',
    'ecs_value_t': 'type ptr',
    'ecs_entities_t': 'ids count alive_count',
    'ecs_query_count_t': 'results entities tables',
    'ecs_table_range_t': 'table offset count',
    'ecs_ref_t': 'entity',
    'ecs_entity_desc_t': 'id name symbol use_low_id',
    'ecs_type_hooks_t': 'ctor on_remove ctx',
    'ecs_type_info_t': 'size alignment hooks',
    'ecs_component_desc_t': 'entity type',
    'ecs_query_desc_t': 'expr flags group_by order_by order_by_callback',
    'ecs_query_t': ('world terms term_count ids flags field_count data_fields '
                    'row_fields shared_readonly_fields'),
    'ecs_term_ref_t': 'id',
    'ecs_term_t': 'id src inout oper field_index',
    'ecs_system_desc_t': 'entity query phase callback ctx ctx_free interval immediate',
    'ecs_iter_t': 'world stage table count entities delta_time ctx param field_count row_fields flags query',
}
SCALARS = {
    'void': 'Void', '_Bool': 'CBool', 'char': 'CChar',
    'signed char': 'CSChar', 'unsigned char': 'CUChar',
    'short': 'CShort', 'unsigned short': 'CUShort',
    'int': 'CInt', 'unsigned int': 'CUInt',
    'long': 'CLong', 'unsigned long': 'CULong',
    'long long': 'CLongLong', 'unsigned long long': 'CULongLong',
    'float': 'CFloat', 'double': 'CDouble', 'size_t': 'CSize',
    'ptrdiff_t': 'CPtrDiff',
    **{f'{sign}int{bits}_t': ('U' if sign else 'I') + str(bits)
       for sign in ('', 'u') for bits in (8, 16, 32, 64)},
}
KEYWORDS = set('return throw throws panic struct import if unless is match else while do for true false and or not as'.split())


class Unsupported(Exception):
    """A C type cannot be represented faithfully in this binding."""


def writable(spelling):
    if spelling.endswith('@'):
        return spelling[:-1] + '~@'
    return '~' + spelling


def generate(header, clang_args):
    unit = c.Index.create().parse(str(header), args=['-x', 'c', '-std=c11', '-I' + str(header.parent), *clang_args])
    errors = [str(d) for d in unit.diagnostics if d.severity >= c.Diagnostic.Error]
    if errors:
        raise SystemExit('\n'.join(errors))

    nodes = list(unit.cursor.get_children())
    typedefs = {n.spelling: n for n in nodes if n.kind == c.CursorKind.TYPEDEF_DECL}
    headers = {header, *(header.parent / 'flecs/addons' / f'{n}.h'
                         for n in ('system', 'pipeline', 'frame'))}
    log_header = header.parent / 'flecs/addons/log.h'
    declarations = {}

    def translate(t, needed, through_pointer=False):
        if t.is_volatile_qualified():
            raise Unsupported(t.spelling)
        if t.kind in (c.TypeKind.POINTER, c.TypeKind.INCOMPLETEARRAY):
            # In a C parameter list an unsized array is adjusted to a pointer.
            target = t.get_pointee() if t.kind == c.TypeKind.POINTER else t.element_type
            result = translate(target, needed, through_pointer=True)
            if not target.is_const_qualified():
                # Qualify the immediately preceding pointer, or the base type.
                result = writable(result)
            return result + '@'
        spelling = t.spelling.removeprefix('const ')
        if spelling in SCALARS:
            return SCALARS[spelling]
        if spelling.startswith('struct '):
            spelling = spelling.removeprefix('struct ')
        if spelling not in typedefs or not spelling.startswith('ecs_'):
            raise Unsupported(t.spelling)
        needed.add(spelling)
        decl = typedefs[spelling].underlying_typedef_type
        canonical = decl.get_canonical()
        if canonical.kind == c.TypeKind.RECORD:
            if spelling not in FIELDS and not through_pointer:
                raise Unsupported(spelling + ' by value')
            declarations.setdefault(spelling, 'type ' + spelling)
        elif canonical.kind == c.TypeKind.POINTER and canonical.get_pointee().kind == c.TypeKind.FUNCTIONPROTO:
            # Keep typedefs like size_t and uint64_t in the source signature.
            proto = decl.get_pointee()
            if proto.kind != c.TypeKind.FUNCTIONPROTO or proto.is_function_variadic():
                raise Unsupported(spelling)
            params = [translate(arg, needed) for arg in proto.argument_types()]
            result = translate(proto.get_result(), needed)
            declarations[spelling] = f'alias {spelling} = ({", ".join(params)}): {result}'
        else:
            if canonical.kind == c.TypeKind.ENUM:
                raise Unsupported(spelling)
            result = translate(decl, needed)
            declarations[spelling] = f'alias {spelling} = {result}'
        return spelling

    used = set()
    for record, names in FIELDS.items():
        decl = typedefs[record].underlying_typedef_type.get_declaration().get_definition()
        fields = {f.spelling: f.type for f in decl.get_children() if f.kind == c.CursorKind.FIELD_DECL}
        lines = [f'type {record}:']
        for name in names.split():
            typ = fields[name]
            value = translate(typ, used)
            descriptor = record.endswith('_desc_t') or record in ('ecs_type_info_t', 'ecs_value_t')
            if (descriptor or (record == 'ecs_iter_t' and name == 'flags')) and not typ.is_const_qualified():
                value = writable(value)
            lines.append(f'    {name}: {value}')
        declarations[record] = '\n'.join(lines)
        used.add(record)

    functions, values, skipped = {}, {}, {}
    for node in nodes:
        name = node.spelling
        if not node.location.file:
            continue
        source = Path(node.location.file.name).resolve()
        if source not in headers and not (source == log_header and name == 'ecs_log_last_error'):
            continue
        needed = set()
        if node.kind == c.CursorKind.VAR_DECL and name.startswith('Ecs') and node.type.is_const_qualified():
            try:
                values[name] = f'{name}: {translate(node.type, needed)}'
            except Unsupported:
                continue
        elif node.kind == c.CursorKind.FUNCTION_DECL and name.startswith('ecs_'):
            try:
                if node.type.is_function_variadic():
                    raise Unsupported('variadic')
                params = []
                for index, arg in enumerate(node.get_arguments()):
                    label = arg.spelling or f'arg{index}'
                    if label in KEYWORDS:
                        label += '_'
                    params.append(f'{label}: {translate(arg.type, needed)}')
                result = translate(node.result_type, needed)
                functions[name] = f'{name} := ({", ".join(params)}): {result}'
            except Unsupported as reason:
                skipped[name] = str(reason)
                continue
        else:
            continue
        used.update(needed)
    sections = ['# Generated by generate.py from the Flecs C headers.',
                'header "flecs.h"', '\n'.join(f'{name}: CInt' for name in (
                    'FLECS_TERM_COUNT_MAX', 'ECS_INVALID_PARAMETER', 'ECS_INVALID_OPERATION',
                    'ECS_NAME_IN_USE', 'ECS_ALREADY_DEFINED', 'ECS_OUT_OF_MEMORY')), '\n'.join(declarations[k] for k in sorted(used)),
                '\n'.join(values[k] for k in sorted(values)),
                '\n'.join(functions[k] for k in sorted(functions))]
    if skipped:
        details = '\n'.join(f'{name}: {reason}' for name, reason in sorted(skipped.items()))
        raise SystemExit('Unmapped Flecs functions:\n' + details)
    return '\n\n'.join(sections) + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout', type=Path)
    parser.add_argument('--clang-arg', action='append', default=[])
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    if os.getenv('LIBCLANG_FILE'):
        c.Config.set_library_file(os.environ['LIBCLANG_FILE'])
    content = generate(args.checkout.resolve() / 'include/flecs.h', args.clang_arg)
    with TemporaryDirectory() as work:
        generated = Path(work) / 'raw.at'
        generated.write_text(content)
        subprocess.run(['pat', str(generated)], check=True)
        content = generated.read_text()
    output = Path(__file__).parent / 'src/raw.at'
    if args.check:
        if output.read_text() != content:
            sys.exit('generated Flecs declarations have changed')
    else:
        output.write_text(content)
