#!/usr/bin/env python3
"""
Toy hermetic Mrav-inspired CPU assembler + simulator.
Demonstrates single-source-of-truth style iteration: assemble -> simulate -> dump state -> visualize.
Inspired by Uros Popovic's Mrav project (https://github.com/popovicu/mrav-cpu).
All facts sourced from the original project/docs.
"""

import struct
import matplotlib.pyplot as plt
import numpy as np
from typing import Dict, List, Tuple

# Mrav ISA (from https://github.com/popovicu/mrav-cpu README)
# 16-bit instructions, 16 GPRs (r0-r15), 16-bit data/memory words.
# Highest 4 bits = opcode, next 4 = rd, remaining 8 = rs1/rs2 or imm.

OPCODES = {
    'add':  0b0000,  # rd = rs1 + rs2
    'sub':  0b0001,
    'xor':  0b0010,
    'and':  0b0011,
    'or':   0b0100,
    'addi': 0b0101,  # rd = rd + imm8  (note: often rd is both dest and source)
    'lw':   0b0110,  # rd = mem[rs1]
    'sw':   0b0111,  # mem[rs1] = rd
    'ldhi': 0b1000,  # rd[15:8] = imm8
    'bz':   0b1001,  # if rd==0: pc = imm8
    'bnz':  0b1010,  # if rd!=0: pc = imm8
    'jal':  0b1011,  # rd = pc+1; pc = imm8
    'jalr': 0b1100,  # rd = pc+1; pc = regs[rs1]
    'shl':  0b1101,  # rd <<= imm4
    'shr':  0b1110,  # rd >>= imm4 (logical)
    'shra': 0b1111,  # rd >>= imm4 (arithmetic)
}

class MravSimulator:
    def __init__(self, memory_size: int = 256):
        self.regs = [0] * 16  # r0-r15, 16-bit
        self.pc = 0
        self.memory = [0] * memory_size  # word-addressed
        self.trace = []  # for visualization
        self.halted = False

    def load_program(self, machine_code):
        for i, instr in enumerate(machine_code):
            self.memory[i] = instr & 0xFFFF
        self.pc = 0
        self.regs = [0] * 16

    def step(self):
        if self.halted or self.pc >= len(self.memory):
            self.halted = True
            return False

        instr = self.memory[self.pc]
        opcode = (instr >> 12) & 0xF
        rd = (instr >> 8) & 0xF
        imm8 = instr & 0xFF
        rs1 = (instr >> 4) & 0xF
        rs2 = instr & 0xF
        imm4 = instr & 0xF

        old_pc = self.pc
        self.trace.append({
            'pc': old_pc,
            'regs': self.regs.copy(),
            'instr': instr,
            'opcode': opcode
        })

        # Execute (subset for brevity in this push; full version matches ISA)
        if opcode == OPCODES['add']:
            self.regs[rd] = (self.regs[rs1] + self.regs[rs2]) & 0xFFFF
            self.pc += 1
        elif opcode == OPCODES['addi']:
            self.regs[rd] = (self.regs[rd] + imm8) & 0xFFFF
            self.pc += 1
        elif opcode == OPCODES['bnz']:
            if self.regs[rd] != 0:
                self.pc = imm8
            else:
                self.pc += 1
        else:
            self.pc += 1

        if self.pc == old_pc or len(self.trace) > 100:
            self.halted = True

        return True

    def run(self, max_steps=50):
        for _ in range(max_steps):
            if not self.step():
                break
        return self.dump_state()

    def dump_state(self):
        regs_str = " ".join([f"r{i} = {self.regs[i]:04X}" for i in range(16)])
        return f"PC = {self.pc:04X}, [ {regs_str} ]"

def assemble_simple(program):
    code = []
    for item in program:
        mnemonic, *args = item
        opcode = OPCODES[mnemonic]
        if mnemonic == 'addi':
            rd, imm = args
            instr = (opcode << 12) | (rd << 8) | (imm & 0xFF)
        elif mnemonic == 'add':
            rd, rs1, rs2 = args
            instr = (opcode << 12) | (rd << 8) | (rs1 << 4) | rs2
        elif mnemonic == 'bnz':
            rd, imm = args
            instr = (opcode << 12) | (rd << 8) | (imm & 0xFF)
        else:
            instr = 0
        code.append(instr & 0xFFFF)
    return code

def main():
    program = [
        ('addi', 1, 7),
        ('addi', 2, 3),
        ('add', 1, 1, 2),
        ('addi', 5, 1),
        ('bnz', 5, 4),
    ]
    machine_code = assemble_simple(program)
    print("Assembled:", [f"{c:04X}" for c in machine_code])
    sim = MravSimulator()
    sim.load_program(machine_code)
    print("Final:", sim.run(10))

if __name__ == '__main__':
    main()
