; Вариант 9. Второе задание: сумма попарных произведений.
; Беззнаковая длинная арифметика: сумма хранится как три 16-битных слова.
; R1 — указатель A, R2 — указатель B, R3 — счетчик.
; R4 — элемент B, R5:R6 — младшая/старшая части произведения.
; R7:R8:R9 — младшая/средняя/старшая части суммы.
A EQU 300
B EQU 320
RESULT_LO EQU 350
RESULT_HI EQU 351
RESULT_TOP EQU 352

ORG 0
    LDA [A]
    STA R3
    LDA #301
    STA R1
    LDA #321
    STA R2
    LDA #0
    STA R7
    STA R8
    STA R9
LOOP:
    LDA [R2]         ; загрузить B[i]
    STA R4
    LDA [R1]         ; загрузить A[i]
    MUL R4           ; HI:ACC = A[i]*B[i] (32 бита)
    STA R5           ; младшие 16 бит произведения
    LDA HI
    STA R6           ; старшие 16 бит произведения
    LDA R7
    ADD R5           ; сумма младших половин, устанавливает CF
    STA R7           ; STA не меняет CF
    LDA R8           ; LDA тоже не меняет CF
    ADC R6           ; сумма средних половин С УЧЕТОМ переноса CF
    STA R8
    LDA R9
    ADC #0           ; перенос в старшие 16 бит (48-битная сумма)
    STA R9
    LDA R1
    ADD #1
    STA R1
    LDA R2
    ADD #1
    STA R2
    LDA R3
    SUB #1
    STA R3
    JNZ LOOP
    LDA R7
    STA [RESULT_LO]
    LDA R8
    STA [RESULT_HI]
    LDA R9
    STA [RESULT_TOP]
    HALT

ORG 300
    WORD 6, 2, 3, 1, 4, 5, 2
ORG 320
    WORD 6, 4, 2, 7, 1, 3, 6
ORG 350
    WORD 0, 0, 0
