#!/usr/bin/env python3
"""Put the HighlightPins fields of pins.json into the .kicad_sch and .kicad_pcb of a project.

  insert_fields.py project_dir pins.json

The files are edited as text, so nothing but the fields changes in the diff. An existing field
is updated when its set of pins differs. The fields are hidden. Both the KiCad 8+ (tabs) and the
KiCad 7 (spaces) formats work. Close KiCad first, and check the result with git diff and DRC.
"""
import json
import os
import re
import sys
import uuid

if len(sys.argv) != 3:
    sys.exit(__doc__)
DIR, PINS = sys.argv[1], json.load(open(sys.argv[2]))
FIELD = 'HighlightPins'
VALUE = re.compile(r'\(property "HighlightPins" "([^"]*)"')
PROP_TABS = re.compile(r'\n\t\t\(property "[^"]*" .*?\n\t\t\)(?=\n)', re.S)
PROP_SPACES = re.compile(r'\n    \(property "[^"]*" .*?\n    \)(?=\n)', re.S)


def read(path):
    with open(path, encoding='utf-8', newline='') as f:
        text = f.read()
    if '\r' in text:
        sys.exit(path + ': CRLF line ends are not supported')
    return text


def write(path, text):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(text)


def pin_set(text):
    return {x.strip() for x in text.split(',')}


def update(block, ref):
    """The block with its field updated, None when it has no field."""
    old = VALUE.search(block)
    if not old:
        return None
    if pin_set(old.group(1)) == pin_set(PINS[ref]):
        return block
    print('changed', ref, old.group(1), '->', PINS[ref])
    return block[:old.start(1)] + PINS[ref] + block[old.end(1):]


def insert_pcb(text):
    tabs = text.startswith('(kicad_pcb\n\t')
    done = set()

    def one(m):
        block = m.group(0)
        ref = (re.search(r'\(property "Reference" "([^"]*)"', block)
               or re.search(r'\(fp_text reference "([^"]*)"', block))
        ref = ref and ref.group(1)
        if ref not in PINS:
            return block
        done.add(ref)
        updated = update(block, ref)
        if updated is not None:
            return updated
        if not tabs:
            i = block.index('\n    (property ')
            return block[:i] + f'\n    (property "{FIELD}" "{PINS[ref]}")' + block[i:]
        back = '\n\t\t(layer "B.Cu")' in block
        end = list(PROP_TABS.finditer(block))[-1].end()
        field = (f'\n\t\t(property "{FIELD}" "{PINS[ref]}"\n\t\t\t(at 0 0 0)\n'
                 f'\t\t\t(layer "{"B" if back else "F"}.Fab")\n\t\t\t(hide yes)\n'
                 f'\t\t\t(uuid "{uuid.uuid4()}")\n\t\t\t(effects\n\t\t\t\t(font\n'
                 '\t\t\t\t\t(size 1 1)\n\t\t\t\t\t(thickness 0.15)\n\t\t\t\t)\n'
                 + ('\t\t\t\t(justify mirror)\n' if back else '') + '\t\t\t)\n\t\t)')
        return block[:end] + field + block[end:]

    footprint = (r'\n\t\(footprint "[^\n]*\n.*?\n\t\)(?=\n)' if tabs
                 else r'\n  \(footprint "[^\n]*\n.*?\n  \)(?=\n)')
    return re.sub(footprint, one, text, flags=re.S), done


def insert_sch(text, name):
    tabs = text.startswith('(kicad_sch\n\t')
    done = set()

    def one(m):
        block = m.group(0)
        refs = set(re.findall(r'\(reference "([^"]*)"\)', block))
        if not refs & set(PINS):
            return block
        if len(refs) != 1:
            sys.exit(f'{name}: a symbol of several instances: {refs}')
        ref = refs.pop()
        done.add(ref)
        updated = update(block, ref)
        if updated is not None:
            return updated
        if tabs:
            x, y = re.search(r'\n\t\t\(at (\S+) (\S+)', block).groups()
            end = list(PROP_TABS.finditer(block))[-1].end()
            v10 = '(show_name no)' in block
            field = (f'\n\t\t(property "{FIELD}" "{PINS[ref]}"\n\t\t\t(at {x} {y} 0)\n'
                     + ('\t\t\t(hide yes)\n\t\t\t(show_name no)\n\t\t\t(do_not_autoplace no)\n'
                        if v10 else '')
                     + '\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n'
                     + ('' if v10 else '\t\t\t\t(hide yes)\n') + '\t\t\t)\n\t\t)')
        else:
            x, y = re.search(r'\(at (\S+) (\S+)', block).groups()
            end = list(PROP_SPACES.finditer(block))[-1].end()
            field = (f'\n    (property "{FIELD}" "{PINS[ref]}" (at {x} {y} 0)\n'
                     '      (effects (font (size 1.27 1.27)) hide)\n    )')
        return block[:end] + field + block[end:]

    symbol = (r'\n\t\(symbol\n.*?\n\t\)(?=\n)' if tabs
              else r'\n  \(symbol \(lib_id .*?\n  \)(?=\n)')
    return re.sub(symbol, one, text, flags=re.S), done


boards = [f for f in os.listdir(DIR) if f.endswith('.kicad_pcb')]
if len(boards) != 1:
    sys.exit(f'one .kicad_pcb expected in {DIR}, found {len(boards)}')
result = {}
path = os.path.join(DIR, boards[0])
old = read(path)
new, done_pcb = insert_pcb(old)
if done_pcb != set(PINS):
    sys.exit(f'not on the board: {sorted(set(PINS) - done_pcb)}')
if new != old:
    result[path] = new
done_sch = set()
for name in sorted(os.listdir(DIR)):
    if name.endswith('.kicad_sch'):
        path = os.path.join(DIR, name)
        old = read(path)
        new, done = insert_sch(old, name)
        done_sch |= done
        if new != old:
            result[path] = new
for path, text in result.items():
    write(path, text)
print('board:', len(done_pcb), 'parts, schematic:', len(done_sch), 'parts, files changed:',
      len(result))
if set(PINS) - done_sch:
    print('not in the schematic:', ', '.join(sorted(set(PINS) - done_sch)))
