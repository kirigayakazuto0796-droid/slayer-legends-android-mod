#!/usr/bin/env python3
"""Build a conservative, symbolized damage-pipeline report from ARM64 disassembly."""
import re
from pathlib import Path

root = Path("output/il2cpp-dump")
root.mkdir(parents=True, exist_ok=True)
src = root / "NATIVE-DISASSEMBLY.md"
out = root / "DAMAGE-PIPELINE.md"
if not src.is_file():
    out.write_text("# Damage pipeline\n\nNo native disassembly available.\n", encoding="utf-8")
    raise SystemExit(0)

text = src.read_text(encoding="utf-8", errors="replace")
sections = re.split(r"(?m)^## ", text)[1:]
methods = {}
for section in sections:
    lines = section.splitlines()
    title = lines[0].strip()
    rm = re.search(r"RVA/VA: 0x([0-9A-Fa-f]+)", section)
    if not rm:
        continue
    start = int(rm.group(1), 16)
    ins = []
    for line in lines:
        m = re.match(r"^([0-9A-Fa-f]{16}):\s+(\w+)\s*(.*)$", line)
        if m:
            ins.append((int(m.group(1), 16), m.group(2), m.group(3).strip()))
    methods[start] = (title, section, ins)

targets = {
    "PlayerBase.CalculateSkillDmg": 0x51CEA38,
    "PlayerBase.CalculateSkillDmg_PresetBattle": 0x51D01D0,
    "PlayerBase.GetDmg": 0x51D97E4,
    "PlayerBase.RefreshBattleStat": 0x51E3A10,
    "EnemyBase.GetDmg": 0x53D6D54,
    "EnemyBase.NormalMonsterDmg_Cal": 0x53D7F88,
    "EnemyBase.BossMonsterDmg_Cal": 0x53D80E4,
    "EnemyBase.SpecialBossDmg_Cal": 0x53D82C4,
    "EnemyBase.NormalEnemyAddDmg_Cal": 0x53D938C,
    "EnemyBase.HighHpEnemyAddDmg_Cal": 0x53D9500,
    "EnemyBase.LowHpDmg_Cal": 0x53D968C,
    "EnemyBase.DmgStackEvent": 0x53D98B0,
    "EnemyBase.BossAddSkillDmg_Cal": 0x53D99BC,
    "EnemyBase.BlackOrb_NormalEnemyAddDmg_Cal": 0x53DA624,
    "EnemyBase.ThemeDungeon_NormalEnemyAddDmg_Cal": 0x53DA78C,
    "EnemyBase.Karma_StageBossAddDmg_Cal": 0x53DA8F8,
    "EnemyBase.BlackOrb_BossAddDmg_Cal": 0x53DAAD8,
    "EnemyBase.ThemeDungeon_BossAddDmg_Cal": 0x53DAC40,
}
by_start = {addr: name for name, addr in targets.items()}
lines = [
    "# Damage pipeline (static analysis)",
    "",
    "This report links only method starts and direct ARM64 BL targets visible in the disassembly. It does not prove runtime execution order, register meanings, server authority, or a complete damage formula.",
    "",
    "## Player skill calculation",
    "",
]
for name in ("PlayerBase.CalculateSkillDmg", "PlayerBase.CalculateSkillDmg_PresetBattle"):
    addr = targets[name]
    if addr not in methods:
        lines.append(f"- {name} (0x{addr:X}): not present in this disassembly.")
        continue
    _, _, ins = methods[addr]
    fp = [(a, op, args) for a, op, args in ins if op.startswith(("fadd","fsub","fmul","fdiv","fcvt","scvtf","ucvtf","fcmp"))]
    calls = [(a, int(m.group(1),16)) for a,op,args in ins if op == "bl" and (m := re.search(r"#0x([0-9A-Fa-f]+)", args))]
    lines.append(f"### {name} (0x{addr:X})")
    lines.append(f"- Disassembled instructions: {len(ins)}; direct calls: {len(calls)}; floating-point/conversion operations: {len(fp)}.")
    lines.append("- Direct calls to another selected method start: " + (", ".join(f"{by_start[t]} at 0x{a:X}" for a,t in calls if t in by_start) or "none identified"))
    if name == "PlayerBase.CalculateSkillDmg":
        lines.append("- Repeated arithmetic windows (addresses shown; registers are intentionally not assigned semantic names):")
        for a,op,args in fp:
            if 0x51CF080 <= a <= 0x51CF0A8 or 0x51CF204 <= a <= 0x51CF234 or 0x51CF484 <= a <= 0x51CF4A4 or 0x51CF614 <= a <= 0x51CF634:
                lines.append(f"  - 0x{a:X}: {op} {args}")
    lines.append("")

lines += ["## Enemy damage intake and branches", ""]
for name in ("EnemyBase.GetDmg","EnemyBase.NormalMonsterDmg_Cal","EnemyBase.BossMonsterDmg_Cal","EnemyBase.SpecialBossDmg_Cal"):
    addr=targets[name]
    if addr not in methods:
        lines.append(f"### {name} (0x{addr:X})\n\nMethod not present.\n")
        continue
    _, section, ins=methods[addr]
    calls=[]
    for a,op,args in ins:
        m=re.search(r"#0x([0-9A-Fa-f]+)",args) if op=="bl" else None
        if m:
            t=int(m.group(1),16)
            if t in by_start:
                calls.append((a,by_start[t]))
    lines.append(f"### {name} (0x{addr:X})")
    lines.append(f"- Disassembled instructions: {len(ins)}.")
    lines.append("- Calls to selected damage methods: " + (", ".join(f"{n} at 0x{a:X}" for a,n in calls) or "none identified"))
    sig=re.search(r"Signature: \*\*(.*?)\*\*",section)
    if sig:
        lines.append(f"- Signature: {sig.group(1)}")
    lines.append("")

lines += [
    "## Interpretation limits",
    "",
    "- The skill-calculation routine and enemy damage intake are separate method groups in this dump. No direct BL edge from PlayerBase.CalculateSkillDmg to EnemyBase.GetDmg was identified in the selected disassembly; this does not exclude indirect dispatch, delegates, event paths, or calls through unselected methods.",
    "- BigInteger helper calls and unresolved addresses remain unnamed unless they exactly match a selected method start.",
    "- The IL2CPP dump is partial. Validate conclusions against a complete dump or runtime traces before changing gameplay behavior.",
    "",
]
out.write_text("\n".join(lines), encoding="utf-8")
print(f"Wrote {out}")
