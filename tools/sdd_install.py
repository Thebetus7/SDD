#!/usr/bin/env python3
"""Shared SDD installer for Bash and PowerShell. Requires Python 3.9+."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import quote
from urllib.request import urlopen

START = '<!-- sdd:instructions:start -->'
END = '<!-- sdd:instructions:end -->'
DEPRECATED = ('sdd-spec-high', 'sdd-spec')
TARGETS = ('antigravity', 'cursor', 'opencode', 'continue', 'vscode', 'codex', 'claude')
MENU_OPTIONS = (
    ('antigravity', 'Google Antigravity', 'skills y workflows en .agents/'),
    ('cursor', 'Cursor', 'comandos y reglas en .cursor/'),
    ('vscode', 'VS Code / Copilot', 'prompts y skills en .github/'),
    ('opencode', 'OpenCode', 'comandos en .opencode/'),
    ('continue', 'Continue', 'reglas invocables en .continue/'),
    ('codex', 'Codex CLI (OpenAI)', 'skills y prompts en .codex/'),
    ('claude', 'Claude Code', 'skills en .claude/'),
    ('all', 'Todos los clientes', 'los siete adaptadores de una vez'),
)
RESET = '\x1b[0m'


def menu_move(index, key, count):
    """Return the highlighted index after a navigation key."""
    if count <= 0:
        return 0
    if key == 'up':
        return (index - 1) % count
    if key == 'down':
        return (index + 1) % count
    if key == 'home':
        return 0
    if key == 'end':
        return count - 1
    return index


class MenuTerminal:
    """Single-key input on the real console, with a line-based fallback."""

    def __init__(self):
        self.stream = None
        self.reader = None
        self.unicode = False
        self._fd = None
        self._restore = None
        self._windows = os.name == 'nt'
        try:
            stdout_tty = sys.stdout.isatty()
        except (AttributeError, ValueError, OSError):
            stdout_tty = False
        if self._windows:
            import msvcrt
            self._getwch = msvcrt.getwch
            if stdout_tty:
                self.stream = sys.stdout
                self.unicode = True
            else:
                try:
                    self.stream = open('CON', 'w', encoding='utf-8', errors='replace', buffering=1)
                except OSError:
                    self.stream = None
            try:
                self.reader = sys.stdin if sys.stdin.isatty() else open(
                    'CON', 'r', encoding='utf-8', errors='replace')
            except (OSError, ValueError):
                self.reader = sys.stdin
        else:
            try:
                self.stream = open('/dev/tty', 'r+', encoding='utf-8', errors='replace', buffering=1)
                self.reader = self.stream
                self._fd = self.stream.fileno()
                self.unicode = True
            except OSError:
                try:
                    if sys.stdin.isatty() and stdout_tty:
                        self.stream = sys.stdout
                        self.reader = sys.stdin
                        self._fd = sys.stdin.fileno()
                        self.unicode = True
                except (AttributeError, ValueError, OSError):
                    self.stream = None

    @property
    def available(self):
        return self.stream is not None and self.reader is not None

    def raw(self):
        if self._windows or self._fd is None:
            return
        import termios
        self._restore = termios.tcgetattr(self._fd)
        mode = termios.tcgetattr(self._fd)
        mode[3] &= ~(termios.ICANON | termios.ECHO)
        mode[6][termios.VMIN] = 1
        mode[6][termios.VTIME] = 0
        termios.tcsetattr(self._fd, termios.TCSADRAIN, mode)

    def write(self, text):
        self.stream.write(text)
        self.stream.flush()

    def read_key(self):
        if self._windows:
            ch = self._getwch()
            if ch in ('\x00', '\xe0'):
                return {'H': 'up', 'P': 'down', 'G': 'home', 'O': 'end'}.get(self._getwch(), 'other')
            return self._map_key(ch)
        data = os.read(self._fd, 1)
        if not data:
            return 'cancel'
        ch = data.decode('utf-8', 'replace')
        if ch == '\x1b':
            import select
            if not select.select([self._fd], [], [], 0.05)[0]:
                return 'cancel'
            if os.read(self._fd, 1) != b'[':
                return 'cancel'
            if not select.select([self._fd], [], [], 0.05)[0]:
                return 'cancel'
            code = os.read(self._fd, 1).decode('utf-8', 'replace')
            return {'A': 'up', 'B': 'down', 'H': 'home', 'F': 'end'}.get(code, 'other')
        return self._map_key(ch)

    @staticmethod
    def _map_key(ch):
        if ch in ('\r', '\n'):
            return 'enter'
        if ch == '\x03':
            raise KeyboardInterrupt
        if ch in ('\x7f', '\x08'):
            return 'backspace'
        if ch == '\x1b':
            return 'cancel'
        return {'k': 'up', 'j': 'down'}.get(ch.lower(), ch.lower())

    def close(self):
        if self._restore is not None:
            import termios
            try:
                termios.tcsetattr(self._fd, termios.TCSADRAIN, self._restore)
            except (OSError, termios.error):
                pass
            self._restore = None
        for handle in (self.stream, self.reader):
            if handle is not None and handle not in (sys.stdout, sys.stdin):
                try:
                    handle.close()
                except (OSError, ValueError):
                    pass
        self.stream = self.reader = None


def _enable_ansi(term):
    try:
        if not term.stream.isatty():
            return False
    except (AttributeError, ValueError, OSError):
        return False
    if os.name != 'nt':
        return True
    try:
        import ctypes
        import msvcrt
        handle = msvcrt.get_osfhandle(term.stream.fileno())
        kernel32 = ctypes.windll.kernel32
        mode = ctypes.c_uint32()
        if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            return False
        return bool(kernel32.SetConsoleMode(handle, mode.value | 0x0004))
    except (AttributeError, OSError, ValueError):
        return False


def _style(code, text, color):
    return f'\x1b[{code}m{text}{RESET}' if color else text


def _frame(index, unicode=True, color=True):
    pointer = '❯' if unicode else '>'
    rule = '─' * 52 if unicode else '-' * 52
    hint = ('↑/↓ mover · Enter confirmar · q salir' if unicode
            else 'Arriba/Abajo mover | Enter confirmar | q salir')
    lines = [
        '',
        _style('1;36', '  SDD Universal', color) + _style('2', ' · instalador', color),
        _style('2', '  Spec-Driven Development para tu cliente de IA', color),
        '',
        _style('2', '  ' + rule, color),
        '',
        '  ' + _style('1', 'Selecciona el cliente destino', color),
        '  ' + _style('2', 'Alias: copilot = VS Code · codex-cli = Codex CLI', color),
        '',
    ]
    for position, (_, label, detail) in enumerate(MENU_OPTIONS):
        if position == index:
            lines.append(f'  {_style("36", pointer, color)} {_style("1", label.ljust(20), color)}'
                         f' {_style("2", detail, color)}')
        else:
            lines.append(f'    {label.ljust(20)} {_style("2", detail, color)}')
    lines.extend(['', '  ' + _style('2', hint, color)])
    return '\n'.join(lines)


def _numbered_menu(term):
    options = '\n'.join(f'  {i + 1}) {label} - {detail}'
                        for i, (_, label, detail) in enumerate(MENU_OPTIONS))
    term.write(f'\n  SDD Universal - instalador\n\n{options}\n\n  Selecciona [1-{len(MENU_OPTIONS)}]'
               f' o q para salir: ')
    while True:
        try:
            answer = term.reader.readline()
        except OSError:
            return None
        if not answer:
            raise OSError('Sin terminal interactiva')
        answer = answer.strip().lower()
        if answer in ('q', 'quit', 'salir'):
            return None
        if answer.isdigit() and 1 <= int(answer) <= len(MENU_OPTIONS):
            return MENU_OPTIONS[int(answer) - 1][0]
        term.write(f'  Opción inválida. Selecciona [1-{len(MENU_OPTIONS)}]: ')


def select_target():
    """Show the client menu and return the chosen target, or None if cancelled."""
    term = MenuTerminal()
    if not term.available:
        term.close()
        raise OSError('Sin terminal interactiva')
    try:
        color = not os.environ.get('NO_COLOR')
        if not _enable_ansi(term):
            return _numbered_menu(term)
        term.raw()
        term.write('\x1b[?25l')
        index = 0
        frame = _frame(index, term.unicode, color)
        term.write(frame + '\n')
        lines = frame.count('\n') + 1
        choice = None
        try:
            while True:
                key = term.read_key()
                if key == 'enter':
                    choice = index
                    break
                if key in ('q', 'cancel'):
                    break
                if key.isdigit() and 1 <= int(key) <= len(MENU_OPTIONS):
                    index = int(key) - 1
                else:
                    index = menu_move(index, key, len(MENU_OPTIONS))
                frame = _frame(index, term.unicode, color)
                term.write(f'\x1b[{lines}A\r\x1b[J' + frame + '\n')
                lines = frame.count('\n') + 1
        finally:
            term.write('\x1b[?25h')
        term.write(f'\x1b[{lines}A\r\x1b[J')
        if choice is None:
            return None
        label = MENU_OPTIONS[choice][1]
        check = '✔' if term.unicode else '*'
        term.write(f'  {_style("32", check, color)} {_style("1", label, color)}\n\n')
        return MENU_OPTIONS[choice][0]
    finally:
        term.close()


class Installer:
    def __init__(self, root, source=None):
        self.root = Path(root).resolve()
        self.source = Path(source).resolve() if source else None
        user = quote(os.environ.get('GITHUB_USER', 'Thebetus7'), safe='')
        repo = quote(os.environ.get('GITHUB_REPO', 'SW2-G17-SDD-26-2'), safe='')
        ref = quote(os.environ.get('GITHUB_BRANCH', 'main'), safe='/')
        self.base = f'https://raw.githubusercontent.com/{user}/{repo}/{ref}/'
        self.backup = self.root / '.sdd' / 'backups' / (
            datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
        self.files = {}

    def fetch(self, path):
        if self.source:
            return (self.source / path).read_text(encoding='utf-8-sig')
        with urlopen(self.base + path, timeout=30) as response:
            return response.read().decode('utf-8-sig')

    def safe_path(self, relative):
        path = self.root / relative
        if path.is_symlink() or not path.resolve().is_relative_to(self.root):
            raise ValueError(f'Ruta fuera del proyecto o symlink: {relative}')
        return path

    def preserve(self, path):
        destination = self.backup / path.relative_to(self.root)
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists():
            destination.write_bytes(path.read_bytes())

    def write(self, relative, text):
        path = self.safe_path(relative)
        if path.exists():
            if path.read_text(encoding='utf-8-sig') == text:
                return
            self.preserve(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='\n',
                                         dir=path.parent, delete=False) as temp:
            temp.write(text)
            temp_path = Path(temp.name)
        try:
            temp_path.replace(path)
        finally:
            temp_path.unlink(missing_ok=True)

    def instructions(self, relative, block):
        path = self.safe_path(relative)
        text = path.read_text(encoding='utf-8-sig') if path.exists() else ''
        # Older installers generated the entire file. Preserve it in a backup.
        generated = text.startswith(('# SDD Workflows y Reglas de Desarrollo\n',
                                      '# Instrucciones y Flujos de Desarrollo SDD\n'))
        if generated:
            text = ''
        if START in text or END in text:
            if text.count(START) != 1 or text.count(END) != 1 or text.index(START) > text.index(END):
                raise ValueError(f'Marcadores SDD inválidos en {relative}')
            text = text[:text.index(START)] + block + text[text.index(END) + len(END):]
        else:
            text = text.rstrip() + ('\n\n' if text.strip() else '') + block + '\n'
        self.write(relative, text)

    def retire(self, relative):
        path = self.safe_path(relative)
        if not path.is_file():
            return
        text = path.read_text(encoding='utf-8-sig')
        # Only recognized SDD artifacts, never unrelated files with the same name.
        if re.search(r'^# SDD-Spec-(?:High|Assisted)\b', text, re.M):
            self.preserve(path)
            path.unlink()
        else:
            print(f'Conservado archivo no reconocido: {relative}', file=sys.stderr)

    def prepare(self):
        catalog_text = self.fetch('sdd/catalog.json')
        catalog = json.loads(catalog_text)
        if not isinstance(catalog, list) or not catalog:
            raise ValueError('Catálogo vacío o inválido')
        names = [entry['name'] for entry in catalog]
        if len(names) != len(set(names)) or any(not re.fullmatch(r'[a-z][a-z0-9-]*', n) for n in names):
            raise ValueError('Nombres inválidos o duplicados en catálogo')
        for entry in catalog:
            if not isinstance(entry['description'], str) or not entry['description'].strip():
                raise ValueError('Descripción vacía')
        paths = ['sdd/core.md', 'tools/sdd_validate.py'] + [f'templates/{n}.md' for n in names]
        self.files = {path: self.fetch(path) for path in paths}
        if any(not content.strip() for content in self.files.values()):
            raise ValueError('Archivo descargado vacío')
        # Fetch and validate the whole package before changing any project file.
        compile(self.files['tools/sdd_validate.py'], 'sdd_validate.py', 'exec')
        self.catalog = catalog
        self.catalog_text = catalog_text

    def install(self, target):
        targets = TARGETS if target == 'all' else (target,)
        self.prepare()
        self.write('.sdd/core.md', self.files['sdd/core.md'])
        self.write('.sdd/catalog.json', self.catalog_text)
        self.write('.sdd/tools/sdd_validate.py', self.files['tools/sdd_validate.py'])
        for item in self.catalog:
            self.write(f".sdd/workflows/{item['name']}.md", self.files[f"templates/{item['name']}.md"])
        core_block = (START + '\n## SDD\n\n'
                      'Al ejecutar SDD, leer `.sdd/core.md` y solo el workflow activo en\n'
                      '`.sdd/workflows/`. Aplicar la matriz de autonomía y verificar tareas con\n'
                      '`python3 .sdd/tools/sdd_validate.py`. El núcleo rige los comandos SDD,\n'
                      'sin reemplazar las políticas particulares del proyecto.\n' + END)
        self.instructions('AGENTS.md', core_block)
        for client in targets:
            for item in self.catalog + [dict(name='sdd-planning', description='Alias de sdd-plan-tecnico')]:
                name, description = item['name'], item['description']
                source_name = 'sdd-plan-tecnico' if name == 'sdd-planning' else name
                body = ('Leer `.sdd/core.md` y ejecutar el procedimiento en '
                        f'`.sdd/workflows/{source_name}.md`.\n'
                        'Leer esos archivos con las herramientas disponibles antes de actuar.\n')
                front = f'---\nname: {name}\ndescription: {json.dumps(description, ensure_ascii=False)}\n---\n\n'
                if client in ('antigravity', 'codex'):
                    self.write(f'.agents/skills/{name}/SKILL.md', front + body)
                    if client == 'codex':
                        self.write(f'.codex/skills/{name}/SKILL.md', front + body)
                        self.write(f'.codex/prompts/{name}.md',
                                   f'---\ndescription: {json.dumps(description, ensure_ascii=False)}\n---\n\n'
                                   + body + '\nArgumentos del usuario: $ARGUMENTS\n')
                    if client == 'antigravity':
                        self.write(f'.agents/workflows/{name}.md', '# ' + name + '\n\n' + body)
                elif client == 'cursor':
                    self.write(f'.cursor/commands/{name}.md', '# ' + name + '\n\n' + body)
                    # Explicitly manual rules: workflow bodies are not attached by file glob.
                    self.write(f'.cursor/rules/{name}.mdc', '---\nalwaysApply: false\n---\n\n' + body)
                elif client == 'continue':
                    self.write(f'.continue/rules/{name}.md',
                               front.replace('---\n\n', 'invokable: true\nalwaysApply: false\n---\n\n') + body)
                elif client == 'opencode':
                    self.write(f'.opencode/commands/{name}.md',
                               f'---\ndescription: {json.dumps(description, ensure_ascii=False)}\n---\n\n'
                               + body + '\nArgumentos del usuario: $ARGUMENTS\n')
                elif client == 'claude':
                    self.write(f'.claude/skills/{name}/SKILL.md', front + body)
                elif client == 'vscode':
                    self.write(f'.github/prompts/{name}.prompt.md', front + body)
                    self.write(f'.github/skills/{name}/SKILL.md', front + body)
            if client == 'cursor':
                self.instructions('.cursorrules', core_block)
            elif client == 'vscode':
                self.instructions('.github/copilot-instructions.md', core_block)
            elif client == 'claude':
                self.instructions('CLAUDE.md', core_block)
            elif client == 'codex':
                self.instructions('CODEX.md', core_block)
            if client in ('continue', 'opencode'):
                for item in self.catalog + [dict(name='sdd-planning')]:
                    name = item['name']
                    # Replace only known old SDD rules, which were globally attached.
                    old_paths = [f'.continue/prompts/{name}.prompt']
                    if client == 'opencode':
                        old_paths.append(f'.continue/rules/{name}.md')
                    for relative in old_paths:
                        old = self.safe_path(relative)
                        if old.exists() and re.search(r'^# (?:SDD|🚀 DOC-DEPLOY)', old.read_text(encoding='utf-8-sig'), re.M):
                            self.preserve(old)
                            old.unlink()
            for name in DEPRECATED:
                paths = {
                    'antigravity': [f'.agents/workflows/{name}.md', f'.agents/skills/{name}/SKILL.md'],
                    'codex': [f'.agents/skills/{name}/SKILL.md', f'.codex/skills/{name}/SKILL.md', f'.codex/prompts/{name}.md'],
                    'cursor': [f'.cursor/commands/{name}.md', f'.cursor/rules/{name}.mdc'],
                    'continue': [f'.continue/prompts/{name}.prompt', f'.continue/rules/{name}.md'],
                    'opencode': [f'.opencode/commands/{name}.md', f'.continue/prompts/{name}.prompt', f'.continue/rules/{name}.md'],
                    'vscode': [f'.github/prompts/{name}.prompt.md', f'.github/prompts/{name}.md', f'.github/skills/{name}/SKILL.md'],
                    'claude': [f'.claude/skills/{name}/SKILL.md'],
                }[client]
                for path in paths:
                    self.retire(path)
            if client == 'vscode':
                for item in self.catalog + [dict(name='sdd-planning')]:
                    old = f".github/prompts/{item['name']}.md"
                    path = self.safe_path(old)
                    if path.exists() and path.read_text(encoding='utf-8-sig').startswith('# SDD'):
                        self.preserve(path)
                        path.unlink()
        print('SDD instalado: ' + ', '.join(targets))
        print('Workflows bajo demanda en .sdd/workflows/. Comenzar con /sdd-init o /sdd-adopt.')
        if self.backup.exists():
            print(f'Copias de archivos anteriores: {self.backup}')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    aliases = {'copilot': 'vscode', 'codex-cli': 'codex', 'codex_cli': 'codex'}
    parser.add_argument('--target', choices=TARGETS + ('all',) + tuple(aliases.keys()))
    parser.add_argument('--source', type=Path, help='Repositorio local; sin red')
    parser.add_argument('--destination', type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    target = aliases.get(args.target, args.target)
    if not target:
        try:
            # Works when this installer is piped into the interpreter.
            tty_path = 'CON' if os.name == 'nt' else '/dev/tty'
            with open(tty_path, 'r') as tty_input, open(tty_path, 'w') as tty_output:
                options = TARGETS + ('all',)
                tty_output.write('\n'.join(f'{i + 1}. {name}' for i, name in enumerate(options)) + '\nSelecciona: ')
                tty_output.flush()
                choice = tty_input.readline().strip()
                target = options[int(choice) - 1] if choice.isdigit() and 1 <= int(choice) <= len(options) else choice
        except OSError:
            parser.error('Sin terminal interactiva. Indicar --target cursor (o el cliente deseado).')
    if target not in TARGETS + ('all',):
        parser.error(f'Cliente inválido: {target}')
    try:
        Installer(args.destination, args.source).install(target)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
