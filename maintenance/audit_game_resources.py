"""Inventory the original, installed and candidate resources without running gameplay."""

import argparse
import json
import re
import struct
from hashlib import sha256
from pathlib import Path
from subprocess import run

from bytecode_relocate import BRANCHES
from ljdis import OPS
from ljtool import Dump, decode_module, rc4
from native_test_utils import trees
from patch_v372 import ARCHIVE_CIPHER


STRING_D = {'KSTR', 'GGET', 'GSET', 'ISEQS', 'ISNES', 'USETS'}
STRING_C = {'TGETS', 'TSETS'}
NUMBER_D = {'KNUM', 'ISEQN', 'ISNEN', 'USETN'}


def resource_modules(path, work, label):
    raw = path.read_bytes()
    outer = Dump(rc4(raw[:-10], ARCHIVE_CIPHER))
    assert len(outer.protos) == 1 and outer.rebuild() == outer.raw
    root = outer.protos[0]
    modules = {}
    for index in range(root.nkgc):
        value = root.gc(index)
        if not isinstance(value, bytes) or len(value) < 100:
            continue
        is_hex = len(value)%2 == 0 and re.fullmatch(rb'[A-Fa-f0-9]+', value)
        packet = value.hex().upper().encode() if index == 12 and not is_hex else value
        if not re.fullmatch(rb'[A-Fa-f0-9]+', packet):
            continue
        try:
            code = decode_module(packet)
        except (AssertionError, ValueError):
            continue
        dump = Dump(code)
        assert dump.rebuild() == code
        trees(dump)
        invalid = []
        for proto in dump.protos:
            for pc, word in enumerate(proto.bc):
                opcode = word & 255
                if opcode >= len(OPS):
                    invalid.append([proto.idx, pc, 'opcode', opcode])
                    continue
                op, operand = OPS[opcode], word >> 16
                if op in BRANCHES:
                    target = pc + 1 + operand - 32768
                    if not 0 <= target < proto.nbc:
                        invalid.append([proto.idx, pc, op, target])
                if op in STRING_C:
                    operand &= 255
                if op in STRING_C or op in STRING_D:
                    if operand >= proto.nkgc or not isinstance(proto.gc(operand),bytes):
                        invalid.append([proto.idx,pc,op,'string',operand])
                elif op in NUMBER_D and operand >= proto.nkn:
                    invalid.append([proto.idx,pc,op,'number',operand])
                elif op == 'FNEW' and (operand >= proto.nkgc or proto.gc(operand)!=('child',)):
                    invalid.append([proto.idx,pc,op,'child',operand])
        label_bytes = root.gc(index-1)
        name = bytes.fromhex(label_bytes.decode('ascii')).decode('gbk','replace').strip()
        (work / f'{label}_{index}.ljbc').write_bytes(code)
        modules[index] = {'name':name, 'sha256':sha256(code).hexdigest(), 'bytes':len(code),
                          'prototypes':len(dump.protos), 'instructions':sum(p.nbc for p in dump.protos),
                          'structural_anomalies':invalid}
    assert 12 in modules and 14 in modules and len(modules) >= 40, path
    return {'path':str(path.resolve()), 'sha256':sha256(raw).hexdigest(), 'modules':modules}


def pe_inventory(image):
    assert image[:2]==b'MZ'
    pe = struct.unpack_from('<I',image,0x3c)[0]
    assert image[pe:pe+4]==b'PE\0\0'
    machine, count = struct.unpack_from('<HH',image,pe+4)
    optional_size = struct.unpack_from('<H',image,pe+20)[0]
    optional = pe+24
    magic = struct.unpack_from('<H',image,optional)[0]
    assert magic in (0x10b,0x20b)
    directories = optional + (96 if magic==0x10b else 112)
    sections = [struct.unpack_from('<IIII',image,optional+optional_size+i*40+8)
                for i in range(count)]

    def offset(rva):
        for size,address,raw_size,pointer in sections:
            if address<=rva<address+max(size,raw_size):
                return pointer+rva-address
        raise ValueError(f'RVA {rva:#x} outside file sections')

    imports, import_size = struct.unpack_from('<II',image,directories+8)
    names = []
    if imports:
        start = offset(imports)
        for index in range(max(1,import_size//20)):
            descriptor = struct.unpack_from('<IIIII',image,start+index*20)
            if not any(descriptor):
                break
            name = offset(descriptor[3])
            names.append(image[name:image.index(b'\0',name)].decode('ascii','replace'))
    return {'machine':f'0x{machine:04x}','sections':count,'imported_libraries':names}


def native_inventory(stock, installed):
    files = ('归梦.exe', 'game.bin', 'game.dat', 'Lib/bass.dll', 'Lib/GfxLib_x.dll',
             'Lib/libzplay.dll', 'Lib/LScript.dll', 'Lib/zlibwapi.dll')
    rows = []
    for name in files:
        a, b = (stock/name).read_bytes(), (installed/name).read_bytes()
        rows.append({'file':name,'same_as_original':a==b,'installed_bytes':len(b),
                     'installed_sha256':sha256(b).hexdigest(),'original_pe_header':pe_inventory(a)})
    return rows


def main(args):
    args.work.mkdir(parents=True, exist_ok=True)
    stock = args.stock/'Lib/game.res'
    installed = args.installed/'Lib/game.res'
    versions = {label:resource_modules(path,args.work,label)
                for label,path in (('stock',stock),('installed',installed),('candidate',args.candidate))}
    probes = ['assert(jit.version:match("^LuaJIT 2%.0"))']
    for label, value in versions.items():
        for index in value['modules']:
            probes.append(f'assert(loadfile("{label}_{index}.ljbc"))')
    probes.append(f'print("PASS {len(probes)-1} modules loaded without executing their entry points")')
    script = args.work/'load_modules.lua'
    script.write_text('\n'.join(probes)+'\n',encoding='ascii')
    run([str(args.runtime.resolve()),script.name],cwd=args.work,check=True)
    previous = versions['stock']['modules']
    changed = {}
    for label in ('installed','candidate'):
        current = versions[label]['modules']
        overlap = previous.keys() & current.keys()
        changed[label] = {'same':sorted(i for i in overlap if previous[i]['sha256']==current[i]['sha256']),
                          'changed':sorted(i for i in overlap if previous[i]['sha256']!=current[i]['sha256']),
                          'added':sorted(current.keys()-previous.keys()),'removed':sorted(previous.keys()-current.keys())}
        previous=current
    result = {'resources':versions,'consecutive_changes':changed,
              'native_inventory':native_inventory(args.stock,args.installed),'luajit_loaded':True}
    args.report.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(changed)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for option in ('stock','installed','candidate','runtime','work','report'):
        parser.add_argument('--'+option,type=Path,required=True)
    main(parser.parse_args())
