import copy
import unittest

from independent_eval import evaluate


def rect(x,y,w,h):
    return {"polygon":{"vertices":[{"x":a,"y":b} for a,b in [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]]}}


def fixture():
    room = {"element":{"element_id":"a"},"role":"living","boundary":rect(0,0,4,4)}
    access = {"relation":{"source_element_id":"site","target_element_id":"a"},"opening":rect(0,0,1,.1),"clear_width_m":1}
    plan = {"units":"m","project":{"site":{"site_id":"site"}},"floor":{"spaces":[room],"accesses":[access]}}
    req = {"site_boundary":rect(0,0,8,8),"min_area_by_role":{"living":12},"min_door_width_m":.8,"windows_required":False,"multifloor_required":False}
    return plan,req


class AuditTests(unittest.TestCase):
    def check(self, p,r,name,expected):
        result = evaluate(p,r)
        self.assertEqual(next(c["status"] for c in result["checks"] if c["check"]==name),expected)

    def test_valid_partial(self):
        p,r=fixture()
        for name in ("geometry","containment","overlap","area","access_connectivity","declared_door_width"):
            self.check(p,r,name,"PASS")
        self.assertEqual(evaluate(p,r)["status"],"UNKNOWN")

    def test_overlap(self):
        p,r=fixture()
        room=copy.deepcopy(p["floor"]["spaces"][0])
        room["element"]["element_id"]="b"
        p["floor"]["spaces"].append(room)
        self.check(p,r,"overlap","FAIL")

    def test_outside(self):
        p,r=fixture()
        r["site_boundary"]=rect(0,0,2,2)
        self.check(p,r,"containment","FAIL")

    def test_area(self):
        p,r=fixture()
        r["min_area_by_role"]["living"]=20
        self.check(p,r,"area","FAIL")

    def test_disconnected(self):
        p,r=fixture()
        p["floor"]["accesses"]=[]
        self.check(p,r,"access_connectivity","FAIL")

    def test_width(self):
        p,r=fixture()
        p["floor"]["accesses"][0]["clear_width_m"]=.4
        self.check(p,r,"declared_door_width","FAIL")

    def test_contract_gap(self):
        p,r=fixture()
        r["windows_required"]=True
        self.check(p,r,"windows_required","UNKNOWN")


if __name__=="__main__":
    unittest.main()
