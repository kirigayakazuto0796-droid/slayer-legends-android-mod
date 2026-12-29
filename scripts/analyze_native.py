#!/usr/bin/env python3
"""Heuristic ARM64 arithmetic and control-flow report; not a decompiler."""
import re
from pathlib import Path
root = Path("output/il2cpp-dump")
root.mkdir(parents=True, exist_ok=True)
src = root / "NATIVE-DISASSEMBLY.md"
out = root / "NATIVE-DATAFLOW.md"
if not src.is_file():
    out.write_text("# Native data-flow clues\n\nNo disassembly report available.\n")
    raise SystemExit(0)
text = src.read_text(encoding="utf-8", errors="replace")
sections = re.split(r"(?m)^## ", text)[1:]
records = []
for section in sections:
    lines = section.splitlines()
    title = lines[0].strip()
    rm = re.search(r"RVA/VA: 0x([0-9A-Fa-f]+)", section)
    if not rm:
        continue
    rva = int(rm.group(1), 16)
    ins = []
    for line in lines:
        m = re.match(r"^([0-9A-Fa-f]{16}):\s+(\w+)\s*(.*)$", line)
        if m:
            ins.append((int(m.group(1), 16), m.group(2), m.group(3).strip()))
    if not ins:
        continue
    calls, interesting, constants = [], [], []
    for address, mnemonic, operands in ins:
        if mnemonic in ("bl", "blr"):
            tm = re.search(r"#0x([0-9A-Fa-f]+)", operands)
            calls.append((address, mnemonic, int(tm.group(1), 16) if tm else None))
        fp = mnemonic.startswith(("fadd", "fsub", "fmul", "fdiv", "fcvt", "fmov", "fcmp", "scvtf", "ucvtf", "fcsel"))
        integer = mnemonic.startswith(("add", "sub", "mul", "madd", "msub", "sdiv", "udiv", "cmp", "cmn", "tst", "and", "orr", "eor", "lsl", "lsr", "asr", "sxt", "uxt"))
        immediate = mnemonic in ("mov", "movz", "movk", "movi", "fmov") and "#" in operands
        branch = mnemonic.startswith(("b.", "cb", "tb"))
        if fp or integer or immediate or branch:
            interesting.append((address, mnemonic, operands))
            for value in re.findall(r"#(?:0x[0-9A-Fa-f]+|[-]?[0-9]+)", operands):
                constants.append((address, mnemonic, value, operands))
    records.append((title, rva, len(ins), calls, interesting, constants))
with out.open("w", encoding="utf-8") as f:
    f.write("# Native data-flow clues (heuristic)\n\n")
    f.write("Extracts ARM64 arithmetic, floating-point operations, immediate constants, comparisons, and branches. This does NOT reconstruct C# or prove register meanings. Constants may be enums, offsets, masks, loop bounds, or numeric values; interpret them only with surrounding instructions and call context.\n\n")
    f.write(f"Methods analyzed: **{len(records)}**\n\n")
    for title, rva, count, calls, interesting, constants in records:
        f.write(f"## {title} (0x{rva:X})\n\n")
        f.write(f"- Decoded instructions: {count}\n- Calls: {len(calls)} (BL: {sum(x[1]=='bl' for x in calls)}, BLR: {sum(x[1]=='blr' for x in calls)})\n- Arithmetic/compare/branch clues: {len(interesting)}\n")
        if calls:
            f.write("- Call sites:\n")
            for address, kind, target in calls[:45]:
                dest = f"0x{target:X}" if target is not None else "indirect/unknown"
                f.write(f"  - 0x{address:X}: {kind} -> {dest}\n")
        if constants:
            f.write("- Immediate constants and operands (first 35):\n")
            for address, mnemonic, value, operands in constants[:35]:
                f.write(f"  - 0x{address:X}: {mnemonic} {operands} (immediate {value})\n")
        if interesting:
            f.write("- Selected arithmetic, conversion, compare, and branch instructions (first 100):\n")
            for address, mnemonic, operands in interesting[:100]:
                f.write(f"  - 0x{address:X}: {mnemonic} {operands}\n")
        f.write("\n")
print(f"Wrote {out}; analyzed {len(records)} methods")
