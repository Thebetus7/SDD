#!/usr/bin/env python3
"""SDD document checks. Standard library only; never executes recorded commands."""
import argparse
import hashlib
import re
import sys
from pathlib import Path

START = '<!-- sdd:progress:start -->'
END = '<!-- sdd:progress:end -->'
STATES = ('PENDING', 'IN_PROGRESS', 'TESTING', 'COMPLETED', 'BLOCKED')
SYMBOL = dict(zip(STATES, (' ', '/', '?', 'x', '!')))
TASK = re.compile(r'^### (T[1-9]\d*\.[1-9]\d*) (.+)$', re.M)
FIELD = re.compile(r'^\*\*([^*\n]+):\*\*[ \t]*(.*?)[ \t]*$', re.M)
ID_RE = re.compile(r'\b(PLAN-\d+|RF-\d+\.\d+|SC-\d+\.\d+\.\d+|RB-\d+)\b')
RETIRED_LINE = re.compile(
    r'\b(?:RETIRAD[OA]S?|RETIRED|SUPERSEDED|OBSOLET[OA]S?|CANCELAD[OA]S?|DESCARTAD[OA]S?|SUSTITUID[OA]S?)\b|Superseded by:',
    re.I,
)
NONE_VALUES = {'', '—', '-', 'ninguno', 'none', 'n/a'}


class Invalid(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def read(path):
    require(path.is_file(), f'Falta archivo: {path}')
    return path.read_text(encoding='utf-8-sig')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def optional_meta(text, key):
    values = re.findall(r'^' + re.escape(key) + r':[ \t]*(\S.*?)[ \t]*$', text, re.M)
    require(len(values) <= 1, f'Metadato duplicado: {key}')
    return values[0] if values else None


def meta(text, key):
    values = re.findall(r'^' + re.escape(key) + r':[ \t]*(\S.*?)[ \t]*$', text, re.M)
    require(len(values) == 1, f'Se requiere una sola línea {key}: VALOR')
    return values[0]


def set_meta(text, key, value):
    pattern = r'^' + re.escape(key) + r':[^\n]*$'
    require(len(re.findall(pattern, text, re.M)) <= 1, f'Metadato duplicado: {key}')
    if re.search(pattern, text, re.M):
        return re.sub(pattern, f'{key}: {value}', text, flags=re.M)
    if END in text:
        return text.replace(END, END + f'\n\n{key}: {value}', 1)
    title, rest = text.split('\n', 1)
    return f'{title}\n{key}: {value}\n{rest}'


def concrete(value):
    return bool(value.strip(' `—-')) and not re.search(
        r'pendiente|pending|not_run|por ejecutar|<[^>]+>', value, re.I)


def parse_tasks(text):
    matches = list(TASK.finditer(text))
    require(matches, 'No hay tareas detalladas con título ### Tn.n [TIPO] Nombre')
    all_titles = re.findall(r'^### T\S*.*$', text, re.M)
    require(len(all_titles) == len(matches), 'Título de tarea inválido')
    tasks = []
    seen = set()
    for i, match in enumerate(matches):
        ident, title = match.groups()
        require(ident not in seen, f'ID de tarea duplicado: {ident}')
        seen.add(ident)
        type_match = re.match(r'\[(SETUP|IMPL|TEST|VERIFY)\] .+', title)
        require(type_match, f'{ident}: tipo inválido')
        task_type = type_match.group(1)
        # Only task fields before the next task or next level-2 section belong here.
        block = text[match.end():matches[i + 1].start() if i + 1 < len(matches) else len(text)]
        block = re.split(r'^## ', block, maxsplit=1, flags=re.M)[0]
        pairs = FIELD.findall(block)
        fields = dict(pairs)
        require(len(pairs) == len(fields), f'{ident}: campos duplicados')
        for key in ('Status', 'Depends on', 'Traceability', 'Files', 'Objective',
                    'Work', 'Done when', 'Verification', 'Command', 'Exit code', 'Evidence'):
            require(key in fields and fields[key], f'{ident}: falta **{key}:**')
        require(fields['Status'] in STATES, f'{ident}: Status inválido')
        require(fields['Verification'] in ('PASS', 'FAIL', 'NOT_RUN'),
                f'{ident}: Verification inválido')
        deps_value = fields['Depends on']
        deps = re.findall(r'T[1-9]\d*\.[1-9]\d*', deps_value)
        remainder = re.sub(r'T[1-9]\d*\.[1-9]\d*', '', deps_value)
        require(not remainder.strip(' ,`—-'), f'{ident}: dependencia inválida')
        require(len(deps) == len(set(deps)), f'{ident}: dependencia repetida')
        if fields['Status'] == 'COMPLETED':
            require(fields['Verification'] == 'PASS' and fields['Exit code'] == '0',
                    f'{ident}: COMPLETED requiere PASS y Exit code 0')
            require(concrete(fields['Command']) and concrete(fields['Evidence']),
                    f'{ident}: COMPLETED requiere comando y evidencia concretos')
        if fields['Status'] == 'BLOCKED':
            for key in ('Blocker', 'Source', 'Required action'):
                require(key in fields and concrete(fields[key]), f'{ident}: falta {key} del bloqueo')
        tasks.append(dict(id=ident, title=title, type=task_type, deps=deps, fields=fields))
    by_id = {t['id']: t for t in tasks}
    for index, task in enumerate(tasks):
        for dep in task['deps']:
            require(dep in by_id, f"{task['id']}: dependencia inexistente {dep}")
            require(dep in {t['id'] for t in tasks[:index]},
                    f"{task['id']}: dependencia fuera de orden o ciclo: {dep}")
            if task['fields']['Status'] in ('IN_PROGRESS', 'TESTING', 'COMPLETED'):
                require(by_id[dep]['fields']['Status'] == 'COMPLETED',
                        f"{task['id']}: dependencia {dep} sin completar")
    return tasks


def cell(value):
    return value.replace('|', '\\|').replace('\n', ' ')


def dashboard(tasks):
    counts = {s: sum(t['fields']['Status'] == s for t in tasks) for s in STATES}
    total = len(tasks)
    done = counts['COMPLETED']
    active = counts['IN_PROGRESS'] + counts['TESTING']
    status = ('COMPLETED' if done == total else 'BLOCKED' if counts['BLOCKED'] else
              'IN_PROGRESS' if done or active else 'READY')
    lines = [START, '## Task Progress', '', f'Status: {status}', '',
             '| Métrica | Cantidad |', '| --- | ---: |', f'| Total de tareas | {total} |',
             f'| Tareas realizadas | {done} |', f'| Tareas por realizar | {total - done} |',
             f"| Tareas bloqueadas | {counts['BLOCKED']} |", f'| Tareas en progreso | {active} |',
             f'| Progreso | {100 * done / total:.1f}% |', '',
             '## Registro de tareas', '', '| ID | Estado | Tarea | Evidencia actual |',
             '| --- | --- | --- | --- |']
    for t in tasks:
        lines.append(f"| {t['id']} | {t['fields']['Status']} | {cell(t['title'])} | "
                     f"{cell(t['fields']['Evidence'])} |")
    lines += ['', '## Checklist rápido', '']
    for t in tasks:
        lines.append(f"- [{SYMBOL[t['fields']['Status']]}] {t['id']} {t['title']}")
    lines += ['', END]
    return '\n'.join(lines)


def with_progress(text):
    require(text.startswith('# Tasks:'), 'tasks.md debe empezar con # Tasks: Nombre')
    require(text.count(START) == 1 and text.count(END) == 1,
            'Se requieren exactamente los dos marcadores sdd:progress')
    start, end = text.index(START), text.index(END)
    require(start < end, 'Marcadores de progreso invertidos')
    require(text[:start].strip() == text.splitlines()[0],
            'El tablero debe estar inmediatamente después del título')
    tasks = parse_tasks(text)
    return text[:start] + dashboard(tasks) + text[end + len(END):]


def approved(path):
    text = read(path)
    require(meta(text, 'Status') == 'APPROVED', f'{path}: requiere Status: APPROVED')
    require(re.fullmatch(r'[1-9]\d*', meta(text, 'Version')), f'{path}: Version debe ser entero positivo')
    return text


def extract_active_ids(text):
    """Extract active PLAN/RF/SC/RB IDs, ignoring fenced code blocks and retired lines."""
    stripped = re.sub(r'```.*?```', '', text, flags=re.S)
    stripped = re.sub(r'<!--.*?-->', '', stripped, flags=re.S)
    ids = set()
    for line in stripped.splitlines():
        if RETIRED_LINE.search(line):
            continue
        ids.update(ID_RE.findall(line))
    return ids


def depends_modules_digest(module, plan_text):
    """Resolve Depends-Modules entries to a deterministic sorted 'mod=sha' string."""
    raw = optional_meta(plan_text, 'Depends-Modules')
    if raw is None:
        return ''
    cleaned = raw.strip(' `').lower()
    if cleaned in NONE_VALUES:
        return ''
    require(not re.search(r'pendiente|pending|<[^>]+>', raw, re.I),
            'plan.md: Depends-Modules contiene marcador pendiente')
    items = [item.strip(' `') for item in raw.split(',') if item.strip(' `')]
    require(items, 'plan.md: Depends-Modules vacío o inválido')
    require(len(items) == len(set(items)), 'plan.md: módulos repetidos en Depends-Modules')
    base = module.resolve().parent
    current_name = module.resolve().name
    entries = []
    for name in sorted(items):
        require(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*', name),
                f'plan.md: nombre inválido en Depends-Modules: {name}')
        require(name != current_name, f'plan.md: autodependencia inválida en Depends-Modules: {name}')
        dep_dir = (base / name).resolve()
        require(dep_dir.parent == base and dep_dir.is_dir(),
                f'plan.md: módulo dependiente inexistente: {name}')
        spec_path = dep_dir / 'spec.md'
        baseline_path = dep_dir / '00_INDICE_BASELINE.md'
        if spec_path.is_file():
            approved(spec_path)
            target = spec_path
        elif name == '00-baseline' and baseline_path.is_file():
            read(baseline_path)
            target = baseline_path
        else:
            raise Invalid(f'plan.md: falta spec.md aprobado en módulo dependiente {name}')
        entries.append(f'{name}={sha(target)}')
    return ', '.join(entries)


def plan_inputs(module):
    return {'Spec-SHA256': module / 'spec.md',
            'Constitution-SHA256': module.parent.parent / 'constitution.md'}


def check_plan(module):
    text = approved(module / 'plan.md')
    for key, path in plan_inputs(module).items():
        approved(path)
        require(meta(text, key) == sha(path), f'plan.md: entrada modificada {path.name}; revisar y bind plan')
    expected_deps = depends_modules_digest(module, text)
    actual_deps = optional_meta(text, 'Depends-Modules-SHA256')
    if expected_deps:
        require(actual_deps == expected_deps,
                'plan.md: módulo dependiente modificado o sin vincular; revisar impacto y bind plan')
    elif actual_deps is not None and actual_deps.strip().lower() not in NONE_VALUES:
        require(False, 'plan.md: Depends-Modules-SHA256 desactualizado; revisar y bind plan')
    return text


def bind(module, artifact):
    target = module / f'{artifact}.md'
    text = read(target)
    if artifact == 'plan':
        approved(target)
        inputs = plan_inputs(module)
        expected_deps = depends_modules_digest(module, text)
    else:
        check_plan(module)
        inputs = {'Spec-SHA256': module / 'spec.md', 'Plan-SHA256': module / 'plan.md'}
        expected_deps = ''
    for key, path in inputs.items():
        approved(path)
        text = set_meta(text, key, sha(path))
    if artifact == 'plan':
        if expected_deps:
            text = set_meta(text, 'Depends-Modules-SHA256', expected_deps)
        elif optional_meta(text, 'Depends-Modules-SHA256') is not None:
            text = set_meta(text, 'Depends-Modules-SHA256', '—')
    target.write_text(text, encoding='utf-8')


def check_module(module, strict=False):
    plan = check_plan(module)
    text = read(module / 'tasks.md')
    require(re.fullmatch(r'[1-9]\d*', meta(text, 'Version')), 'tasks.md: Version debe ser entero positivo')
    require(meta(text, 'Spec-SHA256') == sha(module / 'spec.md'), 'tasks.md: spec cambió; revisar y bind tasks')
    require(meta(text, 'Plan-SHA256') == sha(module / 'plan.md'), 'tasks.md: plan cambió; revisar y bind tasks')
    require(text == with_progress(text), 'Tablero desactualizado: ejecutar progress tasks.md')
    task_list = parse_tasks(text)
    spec = read(module / 'spec.md')
    known = set(ID_RE.findall(plan + '\n' + spec))
    covered = set()
    tested_sc = set()
    for task in task_list:
        refs = ID_RE.findall(task['fields']['Traceability'])
        require(refs, f"{task['id']}: trazabilidad sin IDs")
        require(set(refs) <= known, f"{task['id']}: referencias inexistentes {set(refs) - known}")
        covered.update(refs)
        if task['type'] in ('TEST', 'VERIFY'):
            tested_sc.update(ref for ref in refs if ref.startswith('SC-'))
    active = extract_active_ids(plan) | extract_active_ids(spec)
    required_core = {item for item in active if item.startswith(('PLAN-', 'RF-', 'SC-'))}
    missing_core = sorted(required_core - covered)
    require(not missing_core, f'IDs sin cobertura en tasks.md: {", ".join(missing_core)}')
    if strict:
        required_rb = {item for item in active if item.startswith('RB-')}
        missing_rb = sorted(required_rb - covered)
        require(not missing_rb, f'Reglas RB sin cobertura en tasks.md (--strict): {", ".join(missing_rb)}')
        required_sc = {item for item in active if item.startswith('SC-')}
        untested_sc = sorted(required_sc - tested_sc)
        require(not untested_sc,
                f'Criterios SC sin tarea TEST o VERIFY (--strict): {", ".join(untested_sc)}')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    progress = sub.add_parser('progress', help='Generar o comprobar tablero inicial')
    progress.add_argument('path', type=Path)
    progress.add_argument('--check', action='store_true', help='Solo comprobar, sin escribir')
    check = sub.add_parser('check', help='Verificar módulo, tablero y entradas aprobadas')
    check.add_argument('path', type=Path)
    check.add_argument('--strict', action='store_true',
                       help='Exigir también cobertura de RB-* y tarea TEST/VERIFY por cada SC-*')
    binding = sub.add_parser('bind', help='Vincular entradas DESPUÉS de revisión humana/agente')
    binding.add_argument('path', type=Path)
    binding.add_argument('--artifact', choices=('plan', 'tasks'), required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == 'progress':
            original = read(args.path)
            updated = with_progress(original)
            if args.check:
                require(original == updated, 'Tablero desactualizado')
            elif original != updated:
                args.path.write_text(updated, encoding='utf-8')
        elif args.command == 'bind':
            bind(args.path, args.artifact)
        else:
            check_module(args.path, strict=args.strict)
        print(f'OK: {args.command} {args.path}')
        return 0
    except (Invalid, OSError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
