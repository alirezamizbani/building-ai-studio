"""Structural negative controls; not product/runtime tests."""
import copy
import json
import unittest
from registry import REGISTRY, CONTRACTS, VERSION, encode, parse, generate, read_source, validate_contracts


class AuditCorrectionTests(unittest.TestCase):
    def setUp(self):
        self.source=read_source()
        self.registry=json.loads(REGISTRY.read_bytes())
        self.contracts=json.loads(CONTRACTS.read_bytes())

    def test_exact_round_trip(self):
        self.assertEqual(parse(self.source,VERSION),self.registry)
        self.assertEqual(generate(self.registry),self.source)
        self.assertEqual(encode(self.registry),REGISTRY.read_bytes())

    def test_contract_paths(self):
        self.assertEqual(validate_contracts(self.registry,self.contracts)['required_edges'],len(self.contracts['required_edges']))

    def test_tampered_typed_record_rejected(self):
        r=copy.deepcopy(self.registry)
        next(x for x in r['statements'] if x['kind']=='node')['label']='Tampered'
        with self.assertRaises(ValueError):
            generate(r)

    def test_tampered_raw_rejected(self):
        r=copy.deepcopy(self.registry)
        next(x for x in r['statements'] if x['kind']=='node')['raw']+=' '
        with self.assertRaises(ValueError):
            generate(r)

    def test_missing_required_edge_rejected(self):
        r=copy.deepcopy(self.registry)
        a,b=self.contracts['required_edges'][0]
        for x in r['statements']:
            if 'links' in x:
                x['links']=[e for e in x['links'] if (e['source'],e['target'])!=(a,b)]
        with self.assertRaises(ValueError):
            validate_contracts(r,self.contracts)

    def test_forbidden_edge_rejected(self):
        r=copy.deepcopy(self.registry)
        a,b=self.contracts['forbidden_edges'][0]
        r['statements'].append({'kind':'edges','links':[{'source':a,'target':b,'operator':'-->','label':None}]})
        with self.assertRaises(ValueError):
            validate_contracts(r,self.contracts)

    def test_undefined_endpoint_rejected(self):
        changed=self.source.replace(b'L0 --> L1',b'L0 --> UNKNOWN_ID',1)
        self.assertNotEqual(changed,self.source)
        with self.assertRaises(AssertionError):
            parse(changed,VERSION)


if __name__=='__main__':
    unittest.main()
