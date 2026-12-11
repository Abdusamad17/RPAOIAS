"""Окно учебного эмулятора. Запуск: python main.py"""
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path

from cpu import REG_NAMES, NAMES, MODE_NAMES
from assembler import assemble

ROOT = Path(__file__).resolve().parent


class EmulatorApp:
    def __init__(self, window):
        self.window = window
        window.title('Вариант №9 — одноадресный процессор фон Неймана')
        window.geometry('1130x770')
        self.cpu = None
        self.listing = []
        self.after_id = None
        self.status = tk.StringVar(value='Выберите пример и нажмите «Ассемблировать».')
        self.memory_start = tk.StringVar(value='300')
        self.demo = tk.StringVar(value='Поиск максимума')
        self.build()
        self.load_example()

    def build(self):
        bar = ttk.Frame(self.window, padding=8)
        bar.pack(fill='x')
        ttk.Label(bar, text='Пример:').pack(side='left')
        chooser = ttk.Combobox(bar, textvariable=self.demo, width=22, state='readonly',
                               values=['Поиск максимума', 'Свёртка двух массивов'])
        chooser.pack(side='left', padx=5)
        chooser.bind('<<ComboboxSelected>>', lambda _: self.load_example())
        for caption, method in [('Ассемблировать', self.assemble), ('Шаг', self.step),
                                ('Выполнить всё', self.run), ('Сбросить', self.assemble)]:
            ttk.Button(bar, text=caption, command=method).pack(side='left', padx=4)
        ttk.Label(bar, text='Память с адреса:').pack(side='left', padx=(20, 3))
        ttk.Entry(bar, textvariable=self.memory_start, width=7).pack(side='left')
        ttk.Button(bar, text='Показать', command=self.refresh).pack(side='left', padx=4)

        body = ttk.Panedwindow(self.window, orient='horizontal')
        body.pack(fill='both', expand=True, padx=8, pady=4)
        left = ttk.LabelFrame(body, text='Код на учебном ассемблере', padding=5)
        right = ttk.Frame(body)
        body.add(left, weight=3)
        body.add(right, weight=4)
        self.editor = tk.Text(left, font=('Consolas', 10), undo=True, wrap='none')
        self.editor.pack(fill='both', expand=True)
        ttk.Label(left, text='#число · [адрес] · R1 · [R1] · ORG · WORD · МЕТКА:',
                  foreground='#666').pack(anchor='w', pady=4)

        info = ttk.LabelFrame(right, text='Процессор', padding=7)
        info.pack(fill='x')
        self.info = ttk.Label(info, justify='left', font=('Consolas', 11))
        self.info.pack(anchor='w', fill='x')
        self.register_view = ttk.Treeview(info, columns=('register', 'value'), show='headings', height=5)
        self.register_view.heading('register', text='Регистр')
        self.register_view.heading('value', text='Значение (dec / hex)')
        self.register_view.column('register', width=90, stretch=False)
        self.register_view.column('value', width=230)
        self.register_view.pack(fill='x', pady=5)
        self.register_view.bind('<MouseWheel>', lambda event: None)

        mid = ttk.LabelFrame(right, text='Машинные инструкции (16 бит × 2)', padding=5)
        mid.pack(fill='both', expand=True, pady=5)
        self.list_view = ttk.Treeview(mid, columns=('address', 'code', 'asm'), show='headings', height=9)
        for key, name, width in [('address', 'Адрес', 70), ('code', '32-битный код', 120),
                                 ('asm', 'Ассемблер', 235)]:
            self.list_view.heading(key, text=name)
            self.list_view.column(key, width=width, stretch=(key == 'asm'))
        self.list_view.tag_configure('current', background='#dceefc')
        self.list_view.pack(fill='both', expand=True)

        mem = ttk.LabelFrame(right, text='Общая память: адрес → число (16 бит)', padding=5)
        mem.pack(fill='both', expand=True)
        self.mem_view = ttk.Treeview(mem, columns=('addr', 'dec', 'hex'), show='headings', height=7)
        for key, title, width in [('addr', 'Адрес', 90), ('dec', 'Десятичное', 110), ('hex', 'HEX', 100)]:
            self.mem_view.heading(key, text=title)
            self.mem_view.column(key, width=width)
        self.mem_view.pack(fill='both', expand=True)
        ttk.Label(self.window, textvariable=self.status, padding=8, anchor='w',
                  relief='sunken').pack(fill='x')

    def stop_timer(self):
        if self.after_id is not None:
            self.window.after_cancel(self.after_id)
            self.after_id = None

    def load_example(self):
        self.stop_timer()
        filename = 'max.asm' if self.demo.get() == 'Поиск максимума' else 'convolution.asm'
        self.editor.delete('1.0', 'end')
        self.editor.insert('1.0', (ROOT / 'programs' / filename).read_text(encoding='utf-8'))
        self.status.set('Пример загружен. Нажмите «Ассемблировать», затем «Шаг».')
        self.cpu = None
        self.refresh()

    def assemble(self):
        self.stop_timer()
        try:
            cpu, listing, _ = assemble(self.editor.get('1.0', 'end'))
            self.cpu, self.listing = cpu, listing
            self.status.set(f'Готово: {len(listing)} строк с инструкциями и данными. PC = 0.')
            self.refresh()
        except (ValueError, IndexError) as exc:
            messagebox.showerror('Ошибка ассемблера', str(exc))

    def step(self):
        self.stop_timer()
        if self.cpu is None:
            self.assemble()
        if self.cpu is None:
            return
        try:
            self.cpu.step()
            self.status.set('Выполнено инструкций: ' + str(self.cpu.steps) +
                            (' · HALT: программа завершена' if self.cpu.halted else ''))
            self.refresh()
        except (ValueError, RuntimeError) as exc:
            messagebox.showerror('Ошибка процессора', str(exc))

    def run(self):
        self.stop_timer()
        if self.cpu is None:
            self.assemble()
        if self.cpu is None:
            return
        try:
            self.cpu.run()
            self.status.set(f'Программа завершена. Выполнено {self.cpu.steps} инструкций.')
            self.refresh()
        except (ValueError, RuntimeError) as exc:
            messagebox.showerror('Ошибка процессора', str(exc))

    def refresh(self):
        for tree in (self.register_view, self.list_view, self.mem_view):
            tree.delete(*tree.get_children())
        if self.cpu is None:
            self.info.configure(text='Эмулятор ещё не загружен.')
            return
        cpu = self.cpu
        opcode = (cpu.ir >> 24) & 255
        mode = (cpu.ir >> 20) & 15
        operand = cpu.ir & 65535
        self.info.configure(text=(f'PC: {cpu.pc:04X}   IR: {cpu.ir:08X}   '
                                  f'ZF: {cpu.zf}   CF: {cpu.cf}\n'
                                  f'Поля IR: opcode={opcode} ({NAMES.get(opcode, "—")}), '
                                  f'mode={mode} ({MODE_NAMES[mode] if mode < 4 else "—"}), '
                                  f'arg={operand}\n'
                                  f'Команда: {cpu.source.get(cpu.last_pc, "—") if cpu.steps else "—"}'))
        for index, name in enumerate(REG_NAMES):
            val = cpu.regs[index]
            self.register_view.insert('', 'end', values=(name, f'{val:5d} / 0x{val:04X}'))
        for address, words, line in self.listing:
            if len(words) == 2 and address in cpu.source:
                code = f'{words[0]:04X}{words[1]:04X}'
            else:
                code = ' '.join(f'{word:04X}' for word in words)
            tag = ('current',) if address == cpu.pc and address in cpu.source else ()
            self.list_view.insert('', 'end', values=(address, code, line), tags=tag)
        try:
            start = int(self.memory_start.get(), 0)
        except ValueError:
            start = 300
        start = max(0, min(start, len(cpu.memory)-1))
        for addr in range(start, min(start+20, len(cpu.memory))):
            val = cpu.memory[addr]
            self.mem_view.insert('', 'end', values=(addr, val, f'0x{val:04X}'))


if __name__ == '__main__':
    window = tk.Tk()
    EmulatorApp(window)
    window.mainloop()
