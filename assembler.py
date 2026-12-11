"""Двухпроходный транслятор маленького учебного ассемблера."""
import re
from cpu import CPU, MEM_SIZE, OPCODES, REG_NAMES


def number(value, symbols):
    value = value.strip().upper()
    if value in symbols:
        return symbols[value]
    try:
        return int(value, 0)
    except ValueError:
        if re.fullmatch(r'[0-9]+', value):
            return int(value)
        raise ValueError(f'Неизвестное число или метка: {value}')


def parse(text):
    rows = []
    symbols = {}
    pos = 0
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.split(';', 1)[0].strip()
        if not line:
            continue
        if ':' in line:
            label, line = line.split(':', 1)
            label = label.strip().upper()
            if not re.fullmatch(r'[A-Z_][A-Z0-9_]*', label) or label in symbols:
                raise ValueError(f'Строка {lineno}: неверная или повторная метка {label}')
            symbols[label] = pos
            line = line.strip()
            if not line:
                continue
        parts = line.split(None, 1)
        command = parts[0].upper().lstrip('.')
        operand = parts[1].strip() if len(parts) > 1 else ''
        if command == 'EQU':
            raise ValueError(f'Строка {lineno}: используйте ИМЯ EQU ЧИСЛО')
        if len(parts) == 2 and parts[1].upper().startswith('EQU '):
            raise ValueError(f'Строка {lineno}: используйте ИМЯ EQU ЧИСЛО')
        equ = re.fullmatch(r'([A-Za-z_][A-Za-z_0-9]*)\s+EQU\s+(.+)', line, re.I)
        if equ:
            symbols[equ.group(1).upper()] = number(equ.group(2), symbols)
            continue
        if command == 'ORG':
            pos = number(operand, symbols)
            if not 0 <= pos < MEM_SIZE:
                raise ValueError(f'Строка {lineno}: ORG вне памяти')
        elif command == 'WORD':
            data = [x.strip() for x in operand.split(',')]
            if not data or any(not x for x in data):
                raise ValueError(f'Строка {lineno}: нет данных WORD')
            rows.append((lineno, pos, command, operand, raw.strip()))
            pos += len(data)
        elif command in OPCODES:
            rows.append((lineno, pos, command, operand, raw.strip()))
            pos += 2
        else:
            raise ValueError(f'Строка {lineno}: неизвестная команда {command}')
        if pos > MEM_SIZE:
            raise ValueError(f'Строка {lineno}: программа не помещается в память')
    return rows, symbols


def assemble(text):
    # Предварительно выделяем константы EQU: имена могут использоваться далее.
    clean = []
    equs = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.split(';', 1)[0].strip()
        m = re.fullmatch(r'([A-Za-z_][A-Za-z_0-9]*)\s+EQU\s+(.+)', line, re.I)
        if m:
            key = m.group(1).upper()
            if key in equs:
                raise ValueError(f'Строка {lineno}: повторная константа {key}')
            equs[key] = number(m.group(2), equs)
            clean.append('')
        else:
            clean.append(raw)
    rows, labels = parse('\n'.join(clean))
    symbols = {**equs, **labels}
    if len(symbols) != len(equs) + len(labels):
        raise ValueError('Имя используется и как метка, и как константа')
    cpu = CPU()
    used = set()
    listing = []
    for lineno, addr, cmd, operand, raw in rows:
        words = []
        if cmd == 'WORD':
            words = [number(x, symbols) for x in operand.split(',')]
            if any(x < 0 or x > 65535 for x in words):
                raise ValueError(f'Строка {lineno}: WORD вне диапазона 0..65535')
        else:
            if cmd == 'HALT':
                if operand:
                    raise ValueError(f'Строка {lineno}: HALT без операнда')
                mode, argument = 0, 0
            elif cmd.startswith('J'):
                mode, argument = 0, number(operand, symbols)
            else:
                if not operand:
                    raise ValueError(f'Строка {lineno}: у {cmd} должен быть операнд')
                token = operand.strip().upper()
                if token.startswith('#'):
                    mode, argument = 0, number(token[1:], symbols)
                elif token.startswith('[') and token.endswith(']'):
                    val = token[1:-1].strip()
                    if val in REG_NAMES:
                        mode, argument = 3, REG_NAMES.index(val)
                    else:
                        mode, argument = 1, number(val, symbols)
                elif token in REG_NAMES:
                    mode, argument = 2, REG_NAMES.index(token)
                else:
                    raise ValueError(f'Строка {lineno}: укажите #число, [адрес], регистр или [регистр]')
                if cmd == 'STA' and mode == 0:
                    raise ValueError(f'Строка {lineno}: STA #число недопустима')
                if cmd not in ('LDA', 'STA') and mode not in (0, 2):
                    raise ValueError(f'Строка {lineno}: {cmd} может работать только с #числом или регистром')
            if not 0 <= argument <= 65535:
                raise ValueError(f'Строка {lineno}: операнд не помещается в 16 бит')
            if mode in (2, 3) and argument >= len(REG_NAMES):
                raise ValueError(f'Строка {lineno}: неверный регистр')
            if cmd.startswith('J') and argument >= MEM_SIZE:
                raise ValueError(f'Строка {lineno}: адрес перехода вне памяти')
            instruction = (OPCODES[cmd] << 24) | (mode << 20) | argument
            words = [instruction >> 16, instruction & 65535]
            cpu.source[addr] = f'{cmd} {operand}'.strip()
        for offset, word in enumerate(words):
            place = addr + offset
            if place in used or not 0 <= place < MEM_SIZE:
                raise ValueError(f'Строка {lineno}: перекрытие данных/кода по адресу {place}')
            cpu.memory[place] = word
            used.add(place)
        listing.append((addr, words, raw))
    return cpu, listing, symbols
