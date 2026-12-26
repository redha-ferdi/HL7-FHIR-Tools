import json
from pathlib import Path
from datetime import datetime,timezone
import tempfile
import unittest
from src.hl7_tools import Message, HL7Error, inspect, make_ack, mllp_frame, to_fhir, main

ROOT=Path(__file__).resolve().parents[1]
def sample(name): return (ROOT/"samples"/name).read_bytes().decode()

class TestHL7(unittest.TestCase):
    def test_header(self):
        msg=Message(sample("adt-a01.hl7"))
        self.assertEqual(msg.field(msg.msh,1),"|")
        self.assertEqual(msg.control_id,"DEMO-ADT-001")
        self.assertEqual(msg.type,("ADT","A01"))
    def test_inspect_siu(self): self.assertEqual(inspect(Message(sample("siu-s12.hl7")))["appointment_id"],"APT-DEMO-001")
    def test_inspect_orm(self): self.assertEqual(inspect(Message(sample("orm-o01.hl7")))["placer_order_id"],"ORDER-DEMO-001")
    def test_inspect_oru(self): self.assertEqual(inspect(Message(sample("oru-r01.hl7")))["observation_count"],2)
    def test_ack_correlation(self):
        msg=Message(sample("adt-a01.hl7"))
        a=Message(make_ack(msg,"AA","ACK-TEST",datetime(2026,1,1,tzinfo=timezone.utc)))
        self.assertEqual(a.field(a.first("MSA"),2),msg.control_id)
        self.assertEqual(a.field(a.msh,3),msg.field(msg.msh,5))
        self.assertEqual(a.field(a.msh,7),"20260101000000+0000")
    def test_negative_ack(self):
        a=Message(make_ack(Message(sample("adt-a01.hl7")),"AE"))
        self.assertEqual(a.field(a.first("MSA"),1),"AE")
    def test_mllp(self):
        self.assertEqual(Message(mllp_frame(sample("adt-a01.hl7"))).control_id,"DEMO-ADT-001")
    def test_incomplete_frame(self):
        with self.assertRaises(HL7Error): Message("\x0b"+sample("adt-a01.hl7"))
    def test_missing_header(self):
        with self.assertRaises(HL7Error): Message("PID|1")
    def test_multiple_messages(self):
        with self.assertRaises(HL7Error): Message(sample("adt-a01.hl7")*2)
    def test_unsupported_version(self):
        with self.assertRaises(HL7Error): Message(sample("adt-a01.hl7").replace("|2.5\r","|2.3\r"))
    def test_custom_separator(self):
        text=sample("adt-a01.hl7").replace("|","*")
        msg=Message(text)
        self.assertEqual(msg.sep,"*")
        a=Message(make_ack(msg))
        self.assertEqual(a.field(a.first("MSA"),2),"DEMO-ADT-001")
        self.assertLessEqual(len(a.control_id),20)
    def test_adt_fhir(self):
        bundle=to_fhir(Message(sample("adt-a01.hl7")))
        p,e=bundle["entry"]
        self.assertEqual(p["resource"]["identifier"][0]["value"],"DEMO-P001")
        self.assertEqual(p["resource"]["birthDate"],"1990-01-01")
        self.assertEqual(e["resource"]["class"]["code"],"IMP")
        self.assertEqual(e["resource"]["subject"]["reference"],p["fullUrl"])
    def test_oru_fhir(self):
        p,n,s=to_fhir(Message(sample("oru-r01.hl7")))["entry"]
        self.assertEqual(n["resource"]["valueQuantity"]["value"],42.5)
        self.assertEqual(n["resource"]["valueQuantity"]["system"],"http://unitsofmeasure.org")
        self.assertEqual(s["resource"]["valueString"],"Simulation|non clinique")
        self.assertEqual(s["resource"]["subject"]["reference"],p["fullUrl"])
    def test_unknown_mapping(self):
        with self.assertRaises(HL7Error): to_fhir(Message(sample("siu-s12.hl7")))
    def test_invalid_numeric(self):
        with self.assertRaises(HL7Error): to_fhir(Message(sample("oru-r01.hl7").replace("42.5","NaN")))
    def test_invalid_birth_date(self):
        with self.assertRaises(HL7Error): to_fhir(Message(sample("adt-a01.hl7").replace("19900101","19900230")))
    def test_long_ack_id(self):
        with self.assertRaises(HL7Error): make_ack(Message(sample("adt-a01.hl7")),control_id="X"*21)
    def test_unknown_codes(self):
        with self.assertRaises(HL7Error): to_fhir(Message(sample("oru-r01.hl7").replace("fictive^L","fictive^UNSUPPORTED")))
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"result.json"
            args=["fhir",str(ROOT/"samples/adt-a01.hl7"),"--output",str(p)]
            self.assertEqual(main(args),0)
            self.assertEqual(json.loads(p.read_text())["type"],"collection")
            with self.assertRaises(SystemExit) as exc: main(args)
            self.assertEqual(exc.exception.code,2)

if __name__=="__main__": unittest.main()
