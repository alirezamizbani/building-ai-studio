"""Pinned structural index and reproducible Mermaid generator for V8.4.1.
Design validation only, not a product or scientific acceptance test.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re
import collections
import sys

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'MASTER-V8.4.1.txt'
REGISTRY = ROOT / 'registry.json'
CONTRACTS = ROOT / 'audit-contracts.json'
VERSION = '8.4.1'
SHA256 = 'f76887e1e70de9dfe0bb55bb370ef2c0c9a588763709d200d3d69ebdbe86b969'
if not __debug__:
    raise RuntimeError('Run validation without -O; structural assertions must remain enabled.')

IDENT=r'[A-Za-z0-9_]+'
NODE=re.compile(rf'({IDENT})(\[|\{{)"(.*)"(\]|\}})')
SUB=re.compile(rf'subgraph ({IDENT})\["(.*)"\]')
EDGE=re.compile(rf'\s*(<-->|-\.->|-->)(?:\|([^|]*)\|)?\s+({IDENT})')
CLASS=re.compile(rf'class ({IDENT}(?:,{IDENT})*) ({IDENT})')
CLASSDEF=re.compile(rf'classDef ({IDENT}) (.+)')
def parse(data,version):
    records=[]; scopes=[]; syms={}; refs=[]; classes=set(); classrefs=[]
    for i,raw in enumerate(data.decode('utf-8').splitlines(keepends=True),1):
        t=raw.strip()
        if not t: o={'kind':'blank'}
        elif t=='flowchart TB': o={'kind':'flowchart','direction':'TB'}
        elif t=='end': o={'kind':'end','id':scopes.pop()}
        elif t.startswith('%%'): o={'kind':'comment','text':t[2:]}
        elif m:=SUB.fullmatch(t): o={'kind':'subgraph','id':m[1],'label':m[2]}
        elif m:=NODE.fullmatch(t):
            assert (m[2],m[4]) in [('[',']'),('{','}')],(i,t)
            o={'kind':'node','id':m[1],'shape':'rectangle' if m[2]=='[' else 'diamond','label':m[3]}
        elif m:=CLASSDEF.fullmatch(t):
            assert m[1] not in classes;classes.add(m[1]);o={'kind':'class_def','name':m[1],'style':m[2]}
        elif m:=CLASS.fullmatch(t):
            o={'kind':'class','ids':m[1].split(','),'name':m[2]};refs.extend(o['ids']);classrefs.append(m[2])
        else:
            m=re.match(IDENT,t); assert m,(i,t)
            a=m[0]; pos=m.end(); links=[]
            while e:=EDGE.match(t,pos):
                op,lab,b=e.groups();links.append({'source':a,'target':b,'operator':op,'label':lab});refs.extend([a,b]);a=b;pos=e.end()
            assert links and pos==len(t),(i,t)
            o={'kind':'edges','links':links}
        r={'line':i,'scope':'/'.join(scopes),**o,'raw':raw};records.append(r)
        if o['kind'] in ('node','subgraph'):
            assert o['id'] not in syms,(i,o['id']);syms[o['id']]=r
        if o['kind']=='subgraph': scopes.append(o['id'])
    assert not scopes and not (set(refs)-syms.keys()) and not (set(classrefs)-classes)
    assert sum(r['kind']=='flowchart' for r in records)==1 and records[0]['kind']=='flowchart'
    assert {f'M{i:02}' for i in range(1,11)} <= syms.keys()
    counts=collections.Counter(r['kind'] for r in records)
    edges=[e for r in records for e in r.get('links',[])]
    assert len({tuple(e.values()) for e in edges})==len(edges),'duplicate edges'
    return {'schema_version':1,'architecture_version':version,'source_sha256':hashlib.sha256(data).hexdigest(),'counts':{'nodes':counts['node'],'edges':len(edges),'subgraphs':counts['subgraph'],'class_definitions':counts['class_def'],'class_assignments':counts['class']},'statements':records}

def encode(reg):
    header = json.dumps({k:v for k,v in reg.items() if k!='statements'}, ensure_ascii=False, indent=2)[:-2]
    return (header + ',\n  "statements": [\n' + ',\n'.join('    '+json.dumps(r,ensure_ascii=False) for r in reg['statements']) + '\n  ]\n}\n').encode()


def read_source():
    data = SOURCE.read_bytes()
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError('V8.4.1 source differs from pinned SHA-256')
    return data


def generate(reg):
    data = ''.join(r['raw'] for r in reg['statements']).encode()
    if hashlib.sha256(data).hexdigest() != SHA256 or parse(data,VERSION) != reg:
        raise ValueError('Registry typed records or source differ from the pinned source')
    return data


def validate_contracts(reg, contracts):
    if contracts['source_sha256'] != reg['source_sha256'] or contracts['architecture_version'] != VERSION:
        raise ValueError('Contract and registry version/hash mismatch')
    edges = {(e['source'],e['target']) for r in reg['statements'] for e in r.get('links', [])}
    required = {tuple(x) for x in contracts['required_edges']}
    forbidden = {tuple(x) for x in contracts['forbidden_edges']}
    if required - edges or forbidden & edges:
        raise ValueError(f'Gate path violations: missing={required-edges}, forbidden={forbidden&edges}')
    nodes = {r['id'] for r in reg['statements'] if r['kind']=='node'}
    if any(g['id'] not in nodes or not g['requires'] for g in contracts['gates']):
        raise ValueError('Unknown or empty gate contract')
    return {'required_edges':len(required), 'forbidden_edges':len(forbidden), 'gate_contracts':len(contracts['gates'])}


def validate_baseline(reg, baseline_path):
    data = Path(baseline_path).read_bytes()
    baseline = parse(data, '8.4')
    contracts = json.loads(CONTRACTS.read_bytes())
    if baseline['source_sha256'] != contracts['baseline_sha256']:
        raise ValueError('Wrong V8.4 baseline')
    scopes = lambda r:{x['id']:x['scope'] for x in r['statements'] if x['kind'] in ('node','subgraph')}
    old,new = scopes(baseline),scopes(reg)
    if any(k not in new or new[k]!=v for k,v in old.items()):
        raise ValueError('Original node/subgraph ID or scope changed')
    return len(old)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('command', choices=['build','validate','generate'])
    p.add_argument('--baseline', type=Path)
    a = p.parse_args()
    try:
        if a.command=='build':
            REGISTRY.write_bytes(encode(parse(read_source(), VERSION)))
            return
        raw = REGISTRY.read_bytes()
        reg = json.loads(raw)
        data = generate(reg)
        if data != read_source() or encode(reg)!=raw:
            raise ValueError('Round trip not byte-exact')
        checks = validate_contracts(reg,json.loads(CONTRACTS.read_bytes()))
        if a.baseline:
            checks['preserved_baseline_ids']=validate_baseline(reg,a.baseline)
        if a.command=='generate':
            sys.stdout.buffer.write(data)
            return
        print(json.dumps({'status':'STRUCTURAL_PASS','sha256':SHA256,'counts':reg['counts'],**checks},indent=2))
    except (AssertionError, IndexError, OSError, ValueError, KeyError, TypeError) as e:
        p.exit(1, f'Validation failed: {e}\n')


if __name__=='__main__':
    main()
