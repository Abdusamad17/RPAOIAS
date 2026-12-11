"""Простой 16-битный одноадресный виртуальный процессор.

ОЗУ общее: команды и данные находятся в одном списке слов.
Каждая инструкция занимает ровно два 16-битных слова (32 бита).
"""

MEM_SIZE = 4096
MASK = 0xFFFF
REG_NAMES = ['ACC'] + [f'R{i}' for i in range(1, 10)] + ['HI']
OPCODES = {
    'LDA': 1, 'STA': 2, 'ADD': 3, 'ADC': 4, 'SUB': 5,
    'CMP': 6, 'MUL': 7, 'JMP': 8, 'JZ': 9, 'JNZ': 10,
    'JC': 11, 'JNC': 12, 'HALT': 13,
}
NAMES = {value: name for name, value in OPCODES.items()}
MODE_NAMES = ['#число', '[адрес]', 'регистр', '[регистр]']


class CPU:
    def __init__(self):
        self.reset()

    def reset(self):
        self.memory = [0] * MEM_SIZE
        self.regs = [0] * len(REG_NAMES)
        self.pc = 0
        self.ir = 0
        self.last_pc = None
        self.zf = 0
        self.cf = 0
        self.halted = False
        self.steps = 0
        self.source = {}
        self.changed = []

    def address(self, value):
        if not 0 <= value < MEM_SIZE:
            raise ValueError(f'Адрес {value} за пределами ОЗУ (0–{MEM_SIZE-1})')
        return value

    def read_operand(self, mode, argument):
        if mode == 0:
            return argument
        if mode == 1:
            return self.memory[self.address(argument)]
        if mode == 2:
            return self.regs[self.register(argument)]
        if mode == 3:
            return self.memory[self.address(self.regs[self.register(argument)])]
        raise ValueError(f'Неизвестный режим адресации: {mode}')

    def register(self, number):
        if not 0 <= number < len(self.regs):
            raise ValueError(f'Неизвестный регистр: {number}')
        return number

    def write_operand(self, mode, argument, value):
        value &= MASK
        if mode == 1:
            addr = self.address(argument)
            self.memory[addr] = value
            self.changed.append(addr)
        elif mode == 2:
            self.regs[self.register(argument)] = value
        elif mode == 3:
            addr = self.address(self.regs[self.register(argument)])
            self.memory[addr] = value
            self.changed.append(addr)
        else:
            raise ValueError('STA не поддерживает непосредственный операнд')

    def set_zero(self, result):
        self.zf = int((result & MASK) == 0)

    def step(self):
        if self.halted:
            return
        self.changed = []
        position = self.address(self.pc)
        self.last_pc = position
        self.address(position + 1)
        self.ir = (self.memory[position] << 16) | self.memory[position + 1]
        op = (self.ir >> 24) & 255
        mode = (self.ir >> 20) & 15
        reserved = (self.ir >> 16) & 15
        arg = self.ir & MASK
        if reserved != 0 or op not in NAMES:
            raise ValueError(f'Некорректная инструкция по адресу {position}: {self.ir:08X}')
        name = NAMES[op]
        self.pc += 2
        if name == 'HALT':
            self.halted = True
        elif name in ('JMP', 'JZ', 'JNZ', 'JC', 'JNC'):
            should_jump = (name == 'JMP' or
                           name == 'JZ' and self.zf == 1 or
                           name == 'JNZ' and self.zf == 0 or
                           name == 'JC' and self.cf == 1 or
                           name == 'JNC' and self.cf == 0)
            if should_jump:
                self.pc = self.address(arg)
        elif name == 'STA':
            self.write_operand(mode, arg, self.regs[0])
        else:
            # Операции АЛУ получают второй операнд только из регистра
            # либо непосредственно из инструкции. С памятью работает LDA/STA.
            if name != 'LDA' and mode not in (0, 2):
                raise ValueError(f'{name}: арифметика с ОЗУ запрещена')
            value = self.read_operand(mode, arg)
            acc = self.regs[0]
            if name == 'LDA':
                self.regs[0] = value  # MOV не меняет флаги
            elif name in ('ADD', 'ADC'):
                extra = self.cf if name == 'ADC' else 0
                result = acc + value + extra
                self.cf = int(result > MASK)
                self.regs[0] = result & MASK
                self.set_zero(result)
            elif name == 'SUB':
                result = acc - value
                self.cf = int(result < 0)  # CF=1 при заёме
                self.regs[0] = result & MASK
                self.set_zero(result)
            elif name == 'CMP':
                self.cf = int(acc < value)
                self.set_zero(acc - value)
            elif name == 'MUL':
                result = acc * value
                self.regs[0] = result & MASK
                self.regs[10] = (result >> 16) & MASK
                self.cf = int(self.regs[10] != 0)
                self.set_zero(result)
        self.steps += 1

    def run(self, max_steps=10000):
        for _ in range(max_steps):
            if self.halted:
                return
            self.step()
        if not self.halted:
            raise RuntimeError(f'Лимит {max_steps} инструкций: возможен бесконечный цикл')
