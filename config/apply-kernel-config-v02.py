#!/usr/bin/env python3
"""Apply v0.1 + v0.2 kernel options; supports NAME, NAME=m, NAME=str, -NAME."""
import subprocess, sys
opts = []
for path in sys.argv[1:]:
    for line in open(path):
        line = line.split('#')[0].strip()
        if line:
            opts += line.split()
for o in opts:
    if o == 'NR_CPUS_64':
        subprocess.run(['scripts/config', '--set-val', 'NR_CPUS', '64'], check=True)
    elif o.startswith('-'):
        subprocess.run(['scripts/config', '--disable', o[1:]], check=True)
    elif o.endswith('=m'):
        subprocess.run(['scripts/config', '--module', o[:-2]], check=True)
    elif '=' in o:
        k, v = o.split('=', 1)
        subprocess.run(['scripts/config', '--set-str', k, v], check=True)
    else:
        subprocess.run(['scripts/config', '--enable', o], check=True)
subprocess.run(['make', 'olddefconfig'], check=True, stdout=subprocess.DEVNULL)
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
        if o == '-MODULES':
            continue  # v0.2 deliberately re-enables modules
        if cfg.get(o[1:]) in ('y', 'm'): missing.append((o, cfg.get(o[1:])))
    elif o.endswith('=m'):
        if cfg.get(o[:-2]) not in ('m', 'y'): missing.append((o, cfg.get(o[:-2], 'ABSENT')))
    elif '=' in o:
        k, v = o.split('=', 1)
        if cfg.get(k, '').strip('"') != v: missing.append((o, cfg.get(k, 'ABSENT')))
    elif o == 'NR_CPUS_64':
        if cfg.get('NR_CPUS') != '64': missing.append((o, cfg.get('NR_CPUS')))
    elif cfg.get(o) not in ('y', 'm'):
        missing.append((o, cfg.get(o, 'ABSENT')))
mods = [k for k, v in cfg.items() if v == 'm']
print(f"{len(opts)} options requested, {len(missing)} not satisfied, {len(mods)} modules")
for m in missing:
    print("NOT-SATISFIED:", m)
sys.exit(1 if missing else 0)
