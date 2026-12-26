"""Educational HL7 v2.5/2.5.1 subset and FHIR R4 collection exporter."""
import argparse
from datetime import datetime, timezone
import json
import math
from pathlib import Path
import re
from urllib.parse import quote
from uuid import NAMESPACE_URL, uuid4, uuid5


class HL7Error(ValueError):
    pass


class Message:
    def __init__(self, raw):
        if raw.startswith("\x0b"):
            if not raw.endswith("\x1c\r"):
                raise HL7Error("Incomplete MLLP frame")
            raw=raw[1:-2]
        if "\x0b" in raw or "\x1c" in raw:
            raise HL7Error("Unexpected framing control characters")
        lines=[s for s in raw.replace("\r\n","\r").replace("\n","\r").split("\r") if s]
        if not lines or not lines[0].startswith("MSH") or len(lines[0])<8:
            raise HL7Error("Missing or invalid MSH")
        self.sep=lines[0][3]
        self.enc=lines[0][4:8]
        if len(set(self.sep+self.enc))!=5 or not all(33 <= ord(c) <= 126 and not c.isalnum() for c in self.sep+self.enc):
            raise HL7Error("Invalid separators")
        if len(lines[0])<=8 or lines[0][8]!=self.sep:
            raise HL7Error("Invalid MSH encoding characters")
        self.comp,self.rep,self.esc,self.sub=self.enc
        self.segments=[line.split(self.sep) for line in lines]
        if any(not re.fullmatch(r"[A-Z0-9]{3}",s[0]) for s in self.segments):
            raise HL7Error("Invalid segment name")
        if sum(s[0]=="MSH" for s in self.segments)!=1:
            raise HL7Error("Expected exactly one message")
        self.msh=self.segments[0]
        if self.field(self.msh,12) not in {"2.5","2.5.1"}:
            raise HL7Error("Unsupported HL7 version")
        if not self.field(self.msh,10) or not self.field(self.msh,9):
            raise HL7Error("MSH-9 and MSH-10 required")

    def field(self,segment,n):
        if segment[0]=="MSH":
            if n==1: return self.sep
            n-=1
        return segment[n] if 0<=n<len(segment) else ""

    def first(self,name,required=False):
        result=next((s for s in self.segments if s[0]==name),None)
        if result is None and required: raise HL7Error(f"{name} required")
        return result

    def all(self,name): return [s for s in self.segments if s[0]==name]

    def parts(self,value):
        return value.split(self.rep)[0].split(self.comp)

    def decode(self,value):
        mapping={"F":self.sep,"S":self.comp,"R":self.rep,"E":self.esc,"T":self.sub}
        def replace(m):
            code=m.group(1)
            if code not in mapping: raise HL7Error(f"Unsupported escape: {code}")
            return mapping[code]
        if value.count(self.esc)%2: raise HL7Error("Unbalanced escape sequence")
        return re.sub(re.escape(self.esc)+r"(.*?)"+re.escape(self.esc),replace,value)

    @property
    def type(self):
        return tuple(self.parts(self.field(self.msh,9))[:2])

    @property
    def control_id(self): return self.field(self.msh,10)


def inspect(msg):
    result={"version":msg.field(msg.msh,12),"message_type":msg.type[0],
            "trigger":msg.type[1] if len(msg.type)>1 else None,"control_id":msg.control_id,
            "segments":[s[0] for s in msg.segments]}
    pid=msg.first("PID")
    if pid: result["patient_id"]=msg.decode(msg.parts(msg.field(pid,3))[0])
    pv1=msg.first("PV1")
    if pv1: result["visit_id"]=msg.decode(msg.parts(msg.field(pv1,19))[0])
    sch=msg.first("SCH")
    if sch: result["appointment_id"]=msg.decode(msg.parts(msg.field(sch,1))[0])
    orc=msg.first("ORC")
    if orc: result["placer_order_id"]=msg.decode(msg.parts(msg.field(orc,2))[0])
    if msg.all("OBX"): result["observation_count"]=len(msg.all("OBX"))
    return result


def make_ack(msg,code="AA",control_id=None,now=None):
    if code not in {"AA","AE","AR"}: raise HL7Error("Invalid application ACK code")
    control_id=control_id or uuid4().hex[:20]
    if not re.fullmatch(r"[A-Za-z0-9.-]{1,20}",control_id):
        raise HL7Error("Invalid ACK control ID")
    now=now or datetime.now(timezone.utc)
    if now.tzinfo is None: raise HL7Error("ACK timestamp must be timezone aware")
    stamp=now.astimezone(timezone.utc).strftime("%Y%m%d%H%M%S+0000")
    m=msg.msh; f=lambda n:msg.field(m,n)
    trigger=msg.type[1] if len(msg.type)>1 else ""
    kind=msg.comp.join(("ACK",trigger,"ACK"))
    header=msg.sep.join(["MSH",msg.enc,f(5),f(6),f(3),f(4),stamp,"",kind,control_id,f(11),f(12)])
    msa=msg.sep.join(["MSA",code,msg.control_id])
    return header+"\r"+msa+"\r"


def mllp_frame(message):
    if "\x0b" in message or "\x1c" in message: raise HL7Error("Message is already framed or invalid")
    return "\x0b"+message.rstrip("\r\n")+"\r\x1c\r"


def fhir_birthdate(value):
    formats={4:("%Y","%Y"),6:("%Y%m","%Y-%m"),8:("%Y%m%d","%Y-%m-%d")}
    if len(value) not in formats or not value.isascii() or not value.isdigit():
        raise HL7Error("Unsupported birth date")
    fmt,out=formats[len(value)]
    try:
        # strftime year padding varies by platform, so assemble the ISO result explicitly.
        datetime.strptime(value,fmt)
        return "-".join([value[:4]]+([value[4:6]] if len(value)>=6 else [])+([value[6:8]] if len(value)==8 else []))
    except ValueError as exc: raise HL7Error("Invalid birth date") from exc


def identifier(msg,raw,domain):
    pieces=msg.parts(raw)
    value=msg.decode(pieces[0])
    if not value: raise HL7Error(f"Missing {domain} identifier")
    authority=msg.decode(pieces[3].split(msg.sub)[0]) if len(pieces)>3 and pieces[3] else "DEMO"
    return {"system":f"https://example.invalid/id/{domain}/{quote(authority,safe='')}","value":value}


def resource_id(*values):
    return str(uuid5(NAMESPACE_URL,json.dumps(values,ensure_ascii=False)))


def entry(resource):
    return {"fullUrl":"urn:uuid:"+resource["id"],"resource":resource}


def patient(msg):
    pid=msg.first("PID",True)
    if len(msg.all("PID"))!=1: raise HL7Error("Exactly one PID required")
    ident=identifier(msg,msg.field(pid,3),"patient")
    p={"resourceType":"Patient","id":resource_id(ident["system"],ident["value"]),"identifier":[ident]}
    names=msg.parts(msg.field(pid,5))
    family=msg.decode(names[0].split(msg.sub)[0])
    given=[msg.decode(x) for x in names[1:3] if x]
    if family or given:
        name={}
        if family: name["family"]=family
        if given: name["given"]=given
        p["name"]=[name]
    birth=msg.field(pid,7)
    if birth: p["birthDate"]=fhir_birthdate(birth)
    gender={"M":"male","F":"female","O":"other","U":"unknown"}.get(msg.field(pid,8))
    if gender: p["gender"]=gender
    return p


def to_fhir(msg):
    if msg.type not in {("ADT","A01"),("ORU","R01")}:
        raise HL7Error("FHIR conversion supports ADT A01 and ORU R01 only")
    p=patient(msg)
    reference={"reference":"urn:uuid:"+p["id"]}
    resources=[p]
    if msg.type==("ADT","A01"):
        pv1=msg.first("PV1",True)
        if len(msg.all("PV1"))!=1: raise HL7Error("Exactly one PV1 required")
        klass={"I":"IMP","O":"AMB","E":"EMER"}.get(msg.field(pv1,2))
        if not klass: raise HL7Error("Unsupported PV1-2 patient class")
        ident=identifier(msg,msg.field(pv1,19),"encounter")
        resources.append({"resourceType":"Encounter","id":resource_id(ident["system"],ident["value"]),
                         "identifier":[ident],"status":"in-progress",
                         "class":{"system":"http://terminology.hl7.org/CodeSystem/v3-ActCode","code":klass},
                         "subject":reference})
    else:
        if len(msg.all("OBR"))!=1: raise HL7Error("Exactly one OBR supported")
        obs=msg.all("OBX")
        if not obs: raise HL7Error("At least one OBX required")
        for index,segment in enumerate(obs,1):
            components=msg.parts(msg.field(segment,3))
            code=msg.decode(components[0])
            if not code: raise HL7Error("Missing OBX-3 code")
            coding={"code":code}
            if len(components)>1 and components[1]: coding["display"]=msg.decode(components[1])
            system=components[2] if len(components)>2 else ""
            if system not in {"LN","L",""}: raise HL7Error("Unsupported OBX-3 coding system")
            coding["system"]="http://loinc.org" if system=="LN" else "https://example.invalid/codes/observation"
            status={"F":"final","P":"preliminary","C":"corrected","X":"cancelled"}.get(msg.field(segment,11))
            if not status: raise HL7Error("Unsupported OBX-11 status")
            o={"resourceType":"Observation","id":resource_id(p["id"],msg.field(msg.msh,3),msg.control_id,str(index)),
               "status":status,"code":{"coding":[coding]},"subject":reference}
            kind=msg.field(segment,2)
            raw=msg.field(segment,5)
            if kind not in {"NM","ST"} or not raw or msg.rep in raw: raise HL7Error("Unsupported or repeated OBX value")
            value=msg.decode(raw)
            if kind=="NM":
                if not re.fullmatch(r"[+-]?(?:\d+(?:\.\d+)?|\.\d+)",value,flags=re.ASCII):
                    raise HL7Error("Invalid numeric OBX")
                number=float(value)
                if not math.isfinite(number): raise HL7Error("Non-finite OBX value")
                quantity={"value":number}
                units=msg.parts(msg.field(segment,6))
                if units[0]:
                    quantity["unit"]=msg.decode(units[1] if len(units)>1 and units[1] else units[0])
                    if len(units)>2 and units[2]=="UCUM":
                        quantity["system"]="http://unitsofmeasure.org"
                        quantity["code"]=msg.decode(units[0])
                o["valueQuantity"]=quantity
            else:
                o["valueString"]=value
            resources.append(o)
    return {"resourceType":"Bundle","type":"collection","entry":[entry(r) for r in resources]}


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",choices=["inspect","ack","fhir"])
    parser.add_argument("input",type=Path)
    parser.add_argument("--output",type=Path)
    parser.add_argument("--ack-code",choices=["AA","AE","AR"],default="AA")
    parser.add_argument("--mllp",action="store_true",help="Frame ACK with MLLP")
    args=parser.parse_args(argv)
    try:
        if args.mllp and args.command!="ack": raise HL7Error("--mllp requires ack")
        msg=Message(args.input.read_bytes().decode("utf-8-sig"))
        if args.command=="ack":
            result=make_ack(msg,args.ack_code)
            if args.mllp: result=mllp_frame(result)
        else:
            result=json.dumps(inspect(msg) if args.command=="inspect" else to_fhir(msg),indent=2,ensure_ascii=False,allow_nan=False)+"\n"
        if args.output:
            with args.output.open("xb") as file: file.write(result.encode("utf-8"))
        else: print(result,end="")
    except (OSError,ValueError) as exc: parser.exit(2,f"Error: {exc}\n")
    return 0

if __name__=="__main__": raise SystemExit(main())
