import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import diagnostic_evaluator as d
from replay_protocol import valid_result as legacy_valid


def event(method,path,expected,parameters=None):
    return {"data":{"lib":"REST","method":method,"url":"http://local"+path,
                    "parameters":parameters or {},"expectedResponseCodes":[expected]}}


def arm(events,statuses,*,failure=None,transport=(),bodies=None):
    rows,checks=[],[]
    for i,(e,status) in enumerate(zip(events,statuses)):
        data=e["data"]
        expected=data["expectedResponseCodes"]
        body=bodies[i] if bodies else None
        rows.append(d.rd.EventOutcome(i,"replayed",{"method":data["method"],"url":data["url"],
                    "actual_status":status,"actual_body":body}))
        checks.append(d.rd.ExpectationCheck(i,data["method"],data["url"],expected,status,
                      status in expected if status is not None else None))
    return {"log":rows,"checks":checks,"failure":failure,"transport":list(transport),
            "id_map":{},"server":None,"requested":len(events)}


class EvidenceTests(unittest.TestCase):
    def check_unbound(self, kind):
        ref=kind+"2"
        events=[event("GET","/loans",200,{("userId" if kind=="USER" else "bookId"):"@{"+ref+"}"})]
        with self.assertRaises(d.rd.UnmappedIdError) as caught:
            d.rd.build_full_url("GET","http://x/loans","http://local",events[0]["data"]["parameters"],{})
        result=d.binding_failure(caught.exception,events,[])
        self.assertEqual((result["kind"],result["placeholder"],result["index"]),("unbound_input",ref,0))

    def test_unbound_user(self):
        self.check_unbound("USER")

    def test_unbound_book(self):
        self.check_unbound("BOOK")

    def test_intentionally_invalid_literal_is_preserved(self):
        result=d.rd.build_full_url("GET","http://x/loans","http://local",{"userId":1000000001},{})
        self.assertEqual(result,"http://local/loans?userId=1000000001")

    def test_failed_creation_then_identifier_use(self):
        events=[event("POST","/holds",201,{"id":2}),event("GET","/holds",200,{"q":"@{HOLD2}"})]
        a=arm(events,[400])
        failure=d.binding_failure(d.rd.UnmappedIdError("Unmapped placeholder referenced: HOLD2"),events,a["log"])
        self.assertEqual(failure["kind"],"failed_creation")
        self.assertEqual(failure["prior_creations"][0]["status"],400)

    def test_successful_create_without_runtime_binding(self):
        events=[event("POST","/users",201,{"id":2}),event("GET","/loans",200,{"userId":"@{USER2}"})]
        failure=d.binding_failure(d.rd.UnmappedIdError("Unmapped placeholder referenced: USER2"),
                                  events,arm(events,[201])["log"])
        self.assertEqual(failure["kind"],"successful_creation_without_binding")

    def test_fault_induced_http_divergence(self):
        events=[event("POST","/loans",201)]
        result=d.classify("F1",events,[{}],arm(events,[201]),arm(events,[400]))
        self.assertEqual(result["status"],"DETECTED")
        self.assertTrue(result["complete"])

    def test_detected_prefix_survives_later_failure(self):
        events=[event("POST","/loans",201),event("GET","/loans",200)]
        failure={"kind":"unbound_input","index":1}
        result=d.classify("F1",events,[{}],arm(events,[201,200]),arm(events,[400],failure=failure))
        self.assertEqual(result["status"],"DETECTED")
        self.assertFalse(result["complete"])

    def test_missing_response_body_is_unknown(self):
        events=[event("POST","/holds",201),event("POST","/holds",201)]
        result=d.classify("F5",events,[(0,1)],arm(events,[201,201]),arm(events,[201,201]))
        self.assertEqual(result["status"],"NOT_EVALUATED")
        self.assertIsNone(result["verdicts"][0]["verdict"])

    def test_transport_error_blocks_false_detection(self):
        events=[event("POST","/holds",201),event("POST","/loans",201)]
        result=d.classify("F1",events,[{}],arm(events,[201,201]),
                          arm(events,[None,400],transport=[{"kind":"transport_failure","index":0}]))
        self.assertEqual(result["status"],"REPLAY_ERROR")

    def test_healthy_mismatch_is_unknown_and_valid_negative_is_distinct(self):
        events=[event("POST","/loans",201)]
        self.assertEqual(d.classify("B1",events,[{}],arm(events,[400]),arm(events,[400]))["status"],"NOT_EVALUATED")
        self.assertEqual(d.classify("B1",events,[{}],arm(events,[201]),arm(events,[201]))["status"],"NOT_DETECTED")

    def test_f3_finder_matches_rejected_return_but_guard_does_not(self):
        events=[event("POST","/books",201,{"id":1}),
                event("POST","/loans",201,{"userId":1,"bookId":1}),
                event("POST","/holds",201,{"id":1,"userId":2,"bookId":1}),
                event("POST","/holds",201,{"id":2,"userId":3,"bookId":1}),
                event("DELETE","/loans/@{USER1}/@{BOOK1}",404,{"userId":1,"bookId":1}),
                event("DELETE","/holds/@{HOLD1}",200),event("GET","/holds",200,{"q":"@{HOLD1}"})]
        self.assertTrue(d.STATE["F3"](d.original.sfa.TraceObserver(events)))
        self.assertEqual(d.f3_trigger_deletions(events,[201,201,201,201,404,200,200]),[])
        self.assertEqual(d.f3_trigger_deletions(events,[201,201,201,201,200,200,200]),[(5,"HOLD1","BOOK1")])

    def test_versions_and_strict_evidence(self):
        entries={f:{"status":"NOT_APPLICABLE","complete":True,"arms":{},"verdicts":[],
                    "reasons":[{"kind":"policy_exclusion" if f=="C2" else "no_finder_match"}]} for f in d.FAULT_IDS}
        record={"fault_inventory_version":d.VERSION,"pool":0,"trace_index":1,"indices":[1],"trace_hash":"h",
                "status_by_fault":{f:"NOT_APPLICABLE" for f in d.FAULT_IDS},"fault_evidence":entries}
        self.assertTrue(d.valid_result(record,0,1,"h",reusable=True))
        self.assertFalse(legacy_valid(record,[1],reusable=True))
        self.assertFalse(d.valid_result(record,0,1,"different",reusable=True))
        record["status_by_fault"]["C2"]="DETECTED"
        self.assertFalse(d.valid_result(record,0,1,"h"))
        record["status_by_fault"]["C2"]="NOT_APPLICABLE"
        del record["fault_evidence"]["B1"]
        self.assertFalse(d.valid_result(record,0,1,"h"))

    def test_incomplete_positive_cannot_be_reused(self):
        events=[event("POST","/loans",201),event("GET","/loans",200)]
        h=arm(events,[201,200]); f=arm(events,[400],failure={"kind":"unbound_input","index":1})
        entries={x:{"status":"NOT_APPLICABLE","complete":True,"arms":{},"verdicts":[],
                    "reasons":[{"kind":"no_finder_match"}]} for x in d.FAULT_IDS}
        entries["F1"]={**d.classify("F1",events,[{}],h,f),
                       "arms":{"healthy":d.serialize_arm(h,events),"faulty":d.serialize_arm(f,events)}}
        record={"fault_inventory_version":d.VERSION,"pool":0,"trace_index":1,"indices":[1],"trace_hash":"h",
                "status_by_fault":{x:r["status"] for x,r in entries.items()},"fault_evidence":entries}
        self.assertTrue(d.valid_result(record,0,1,"h"))
        self.assertFalse(d.valid_result(record,0,1,"h",reusable=True))


if __name__=="__main__":
    unittest.main(verbosity=2)
