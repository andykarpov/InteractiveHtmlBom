#!/usr/bin/env python3
"""Work out the HighlightPins fields of a board: the far-end pads of the FPGA nets.

For each signal net of the FPGA (no ground, no power) all the pads of the other parts are
taken, except the passives (R, C, L, FB, RN, D, Q, FL): these are taken only when there is
nothing else on the net.

  pins.py board.kicad_pcb pins.json [options]

  --add R14.1        one more pad (can be repeated)
  --remove U22.2     drop a pad (can be repeated)
  --from-fields      start from the HighlightPins fields of the board, not from the rule
  --skip-value TXT   parts whose value starts with TXT count as passives (default: TPD12S016,
                     the ESD chip of HDMI)
  --write-pcb OUT    also save a copy of the board with the (hidden) fields set. Good for an old
                     revision out of the git history; for live sources use insert_fields.py

Needs the pcbnew module of KiCad.
"""
import argparse
import json
import re
from collections import defaultdict

import pcbnew

FIELD = 'HighlightPins'
PASSIVE = re.compile(r'^(R|C|L|FB|RN|D|Q|FL)\d')
POWER = re.compile(r'^/?(.*/)?(GND|AGND|DGND|GNDA|VCC.*|VDD.*|VBUS|\+.*|.*3V3.*|.*1V2.*|V\+.*'
                   r'|5V.*|3\.3V.*|1\.2V.*)$')


def is_power(net):
    return net == '' or net.startswith('unconnected-') or bool(POWER.match(net))


def by_rule(board, skip_value):
    fpga = max((f for f in board.GetFootprints() if 'XC6S' in f.GetValue()),
               key=lambda f: f.GetPadCount())
    nets = {p.GetNetname() for p in fpga.Pads()}
    nets -= {p.GetNetname() for p in fpga.Pads()
             if re.search('^(GND|VCC)', p.GetPinFunction() or '')}
    nets = {n for n in nets if not is_power(n)}
    ends = defaultdict(set)
    for f in board.GetFootprints():
        ref = f.GetReference()
        if ref == fpga.GetReference():
            continue
        second = bool(PASSIVE.match(ref)) or f.GetValue().startswith(skip_value)
        for p in f.Pads():
            if p.GetNetname() in nets and p.GetNumber():
                ends[p.GetNetname()].add((ref, p.GetNumber(), second))
    pins = defaultdict(set)
    for net in nets:
        first = [e for e in ends[net] if not e[2]]
        for ref, num, _ in first or ends[net]:
            pins[ref].add(num)
    return pins, sorted(n for n in nets if not ends[n])


def by_fields(board):
    pins = defaultdict(set)
    for f in board.GetFootprints():
        for q in f.GetFields():
            if q.GetName() == FIELD and q.GetText():
                pins[f.GetReference()] |= {x.strip() for x in q.GetText().split(',')}
    return pins


def pin_key(s):
    return (0, int(s), '') if s.isdigit() else (1, 0, s)


def main():
    a = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('board')
    a.add_argument('pins')
    a.add_argument('--add', action='append', default=[])
    a.add_argument('--remove', action='append', default=[])
    a.add_argument('--from-fields', action='store_true')
    a.add_argument('--skip-value', default='TPD12S016')
    a.add_argument('--write-pcb')
    a = a.parse_args()

    board = pcbnew.LoadBoard(a.board)
    rule, no_end = by_rule(board, a.skip_value)
    pins = by_fields(board) if a.from_fields else rule
    for x in a.remove:
        ref, num = x.rsplit('.', 1)
        pins[ref].discard(num)
    for x in a.add:
        ref, num = x.rsplit('.', 1)
        f = board.FindFootprintByReference(ref)
        if not f or num not in [p.GetNumber() for p in f.Pads()]:
            raise SystemExit('no such pad: ' + x)
        pins[ref].add(num)
    res = {r: ','.join(sorted(v, key=pin_key)) for r, v in sorted(pins.items()) if v}
    with open(a.pins, 'w') as f:
        json.dump(res, f, indent=1)
    print(sum(len(v.split(',')) for v in res.values()), 'pads of', len(res), 'parts')
    if no_end:
        print('nets that end at the FPGA, nothing to probe:', ', '.join(no_end))
    if a.from_fields:
        miss = [f'{r}.{n}' for r in sorted(rule) for n in sorted(rule[r] - pins[r], key=pin_key)]
        print('in the rule but not in the fields:', ', '.join(miss) or 'none')
    if a.write_pcb:
        for f in board.GetFootprints():
            if f.GetReference() in res:
                f.SetField(FIELD, res[f.GetReference()])
                next(q for q in f.GetFields() if q.GetName() == FIELD).SetVisible(False)
        pcbnew.SaveBoard(a.write_pcb, board, True)


main()
