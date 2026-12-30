"""VM collector boundaries. Consume bounded provider records, never enable a session."""

import re
import xml.etree.ElementTree as ET
from contextlib import contextmanager

from supervisor import check


@contextmanager
def notification(root, leaf):
    from native import known_local
    from watch import observe_add

    check(
        root.parent == known_local()
        and re.fullmatch(r"F2D0-Probe-[a-f0-9]{32}", root.name)
        and leaf in {"allow", "sharing", "private", "fixture.db"},
        "BOUNDARY",
    )
    with observe_add(root, leaf):
        yield


def security(xml, paths, subjects, previous):
    """One trusted EvtRender XML record. Maps live only inside the guest."""
    check(len(xml) <= 65536 and "<!" not in xml, "XML")
    tree = ET.fromstring(xml)  # noqa: S314
    system = tree.find("{*}System")
    check(
        system.find("{*}Provider").get("Name") == "Microsoft-Windows-Security-Auditing"
        and system.findtext("{*}Channel") == "Security",
        "PROVIDER",
    )
    number = int(system.findtext("{*}EventRecordID"))
    event = int(system.findtext("{*}EventID"))
    check(number > previous and event in (4656, 4663, 4658), "RECORD")
    fields = {}
    for item in tree.findall("./{*}EventData/{*}Data"):
        key = item.attrib["Name"]
        check(key not in fields, "DUPLICATE")
        fields[key] = item.text
    pid = int(fields["ProcessId"], 0)
    subject = subjects[(fields["SubjectUserSid"], int(fields["SubjectLogonId"], 0), pid)]
    result = {
        "record": number,
        "event": event,
        "generation": subject,
        "handle": int(fields["HandleId"], 0),
        "time": system.find("{*}TimeCreated").attrib["SystemTime"],
    }
    keywords = int(system.findtext("{*}Keywords"), 0) & 0x30000000000000
    check(keywords in (0x10000000000000, 0x20000000000000), "OUTCOME")
    result["failure"] = keywords == 0x10000000000000
    check(event == 4656 or not result["failure"], "OUTCOME")
    if event != 4658:
        check(fields["ObjectType"] == "File" and fields["ObjectName"] in paths, "SCOPE")
        result.update(label=paths[fields["ObjectName"]], mask=int(fields["AccessMask"], 0))
    return result


def etw(records, approved, session, paths, processes, loss):
    """Decoded FileIo/Create + OpEnd pairs only. External decoder pins TDH schema."""
    check(
        approved is True
        and session
        and len(loss) == 3
        and all(type(x) is int and x == 0 for x in loss),
        "ETW_GATE",
    )
    pending = {}
    completed = []
    for n, r in enumerate(records, 1):
        check(
            r["session"] == session
            and r["ordinal"] == n
            and r["provider"] == "90cbdc39-4a3e-11d1-84f4-0000f80464e3",
            "ETW_STREAM",
        )
        key = r["irp"]
        check(key and r["tick"] > 0, "ETW_KEY")
        if r["opcode"] == 64:
            check(key not in pending and r["file_object"] and r["path"] in paths, "CREATE")
            pending[key] = {
                "generation": processes[(r["pid"], r["start"])],
                "label": paths[r["path"]],
                "tick": r["tick"],
                "object_cookie": r["file_object"],
                "share": r["share"],
                "options": r["options"],
            }
        else:
            check(r["opcode"] == 76 and key in pending, "OP_END")
            begin = pending.pop(key)
            check(r["tick"] >= begin["tick"], "CLOCK")
            completed.append(dict(begin, status=r["status"], end=r["tick"]))
    check(completed and not pending, "DRAIN")
    return completed


def selftest():
    paths = {"lab": "db"}
    xml = """<Event><System><Provider Name="Microsoft-Windows-Security-Auditing"/>
    <Channel>Security</Channel><EventID>4656</EventID><EventRecordID>2</EventRecordID>
    <Keywords>0x8010000000000000</Keywords><TimeCreated SystemTime="t"/></System>
    <EventData>"""
    for k, v in {
        "ProcessId": 1,
        "SubjectUserSid": "A",
        "SubjectLogonId": 2,
        "HandleId": 0,
        "ObjectType": "File",
        "ObjectName": "lab",
        "AccessMask": "0x1",
    }.items():
        xml += f'<Data Name="{k}">{v}</Data>'
    xml += "</EventData></Event>"
    args = (xml, paths, {("A", 2, 1): "peer"})
    check(security(*args, 1)["failure"], "NEGATIVE")
    shared = {"session": "s", "provider": "90cbdc39-4a3e-11d1-84f4-0000f80464e3", "irp": 2}
    pair = [
        dict(
            shared,
            ordinal=1,
            opcode=64,
            tick=1,
            file_object=3,
            path="lab",
            pid=1,
            start=4,
            share=7,
            options=0,
        ),
        dict(shared, ordinal=2, opcode=76, tick=2, status=0),
    ]

    def decode(rows, enabled=True, lost=0):
        return etw(rows, enabled, "s", paths, {(1, 4): "owner"}, (lost, 0, 0))

    check(decode(pair)[0]["label"] == "db", "PAIR")
    for case in (
        lambda: security(*args, 2),
        lambda: decode(pair, False),
        lambda: decode(pair, True, 1),
        lambda: decode(pair[:1]),
    ):
        try:
            case()
        except RuntimeError:
            continue
        raise RuntimeError("FALSE_ACCEPT")
    print("6 simulated adapter checks")
