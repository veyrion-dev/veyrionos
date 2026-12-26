#!/usr/bin/env python3
"""Apply config/kernel-options.txt to the kernel .config in cwd, then verify."""
import subprocess, sys, os
opts_file = sys.argv[1] if len(sys.argv) > 1 else 'kernel-options.txt'
opts = []
for line in open(opts_file):
    line = line.strip()
    if line and not line.startswith('#'):
        opts += line.split()
for o in opts:
    if o == 'NR_CPUS_64':
        subprocess.run(['scripts/config', '--set-val', 'NR_CPUS', '64'], check=True)
    elif o.startswith('-'):
        subprocess.run(['scripts/config', '--disable', o[1:]], check=True)
    elif '=' in o:
        k, v = o.split('=', 1)
        subprocess.run(['scripts/config', '--set-str', k, v], check=True)
    else:
        subprocess.run(['scripts/config', '--enable', o], check=True)
subprocess.run(['make', 'olddefconfig'], check=True,
               stdout=subprocess.DEVNULL)
cfg = {}
for line in open('.config'):
    line = line.strip()
    if line.startswith('CONFIG_') and '=' in line:
        k, v = line[7:].split('=', 1); cfg[k] = v
    elif line.startswith('# CONFIG_') and line.endswith('is not set'):
        cfg[line[9:-11]] = 'n'
missing = []
for o in opts:
    if o.startswith('-'):
        if cfg.get(o[1:]) == 'y': missing.append((o, 'still y'))
    elif '=' in o:
        k, v = o.split('=', 1)
        if cfg.get(k, '').strip('"') != v: missing.append((o, cfg.get(k, 'ABSENT')))
    elif o == 'NR_CPUS_64':
        if cfg.get('NR_CPUS') != '64': missing.append((o, cfg.get('NR_CPUS')))
    elif cfg.get(o) != 'y':
        missing.append((o, cfg.get(o, 'ABSENT')))
mods = [k for k, v in cfg.items() if v == 'm']
print(f"{len(opts)} options requested, {len(missing)} not satisfied, {len(mods)} modules")
for m in missing:
    print("NOT-SATISFIED:", m)
if mods:
    print("MODULES PRESENT:", mods)
sys.exit(1 if (missing or mods) else 0)
