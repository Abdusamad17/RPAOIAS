"""Автоматические проверки: python tests.py"""
from pathlib import Path
import random
from assembler import assemble

BASE = Path(__file__).resolve().parent


def check(filename, pairs, expected):
    source = (BASE / 'programs' / filename).read_text(encoding='utf-8')
    cpu, listing, symbols = assemble(source)
    for address, value in pairs:
        cpu.memory[address] = value
    cpu.run()
    assert cpu.halted
    actual = (cpu.memory[350] if filename == 'max.asm' else
              cpu.memory[350] + (cpu.memory[351] << 16) + (cpu.memory[352] << 32))
    assert actual == expected, (filename, actual, expected)
    return cpu.steps


def run_tests():
    print('Пример поиска:', check('max.asm', [], 34))
    print('Пример свёртки:', check('convolution.asm', [], 52))
    print('Большие числа:', check('convolution.asm',
          [(301+i, 65535) for i in range(6)] + [(321+i, 65535) for i in range(6)],
          6*65535**2))
    rng = random.Random(42)
    for _ in range(30):
        arr = [rng.randrange(65536) for _ in range(6)]
        check('max.asm', [(301+i, x) for i, x in enumerate(arr)], max(arr))
        other = [rng.randrange(65536) for _ in range(6)]
        check('convolution.asm',
              [(301+i, x) for i, x in enumerate(arr)] +
              [(321+i, x) for i, x in enumerate(other)],
              sum(a*b for a, b in zip(arr, other)))
    print('УСПЕХ: 63 проверки (3 фиксированных + 60 случайных).')


if __name__ == '__main__':
    run_tests()
