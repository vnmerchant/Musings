#!/usr/bin/env python3
"""Generate minimal ELF64 headers with specified e_machine values."""
import struct

def make_elf64(machine, filename):
    e_ident = b'\x7fELF' + b'\x02' + b'\x01' + b'\x01' + b'\x00' + b'\x00' + b'\x00'*7
    e_type = 1  # ET_REL
    e_machine = machine
    e_version = 1
    e_entry = 0
    e_phoff = 0
    e_shoff = 0
    e_flags = 0
    e_ehsize = 64
    e_phentsize = 0
    e_phnum = 0
    e_shentsize = 0
    e_shnum = 0
    e_shstrndx = 0
    header = struct.pack('<16sHHIQQQIHHHHHH',
                         e_ident, e_type, e_machine, e_version,
                         e_entry, e_phoff, e_shoff, e_flags,
                         e_ehsize, e_phentsize, e_phnum,
                         e_shentsize, e_shnum, e_shstrndx)
    with open(filename, 'wb') as f:
        f.write(header)
    print(f"Created {filename} with e_machine={machine}")

if __name__ == "__main__":
    make_elf64(62, 'x86_64.elf')
    make_elf64(183, 'aarch64.elf')
    make_elf64(243, 'riscv.elf')
    make_elf64(272, 'chili.elf')   # EM_CHILI
    make_elf64(271, 'lst.elf')
    make_elf64(999, 'unknown.elf')
