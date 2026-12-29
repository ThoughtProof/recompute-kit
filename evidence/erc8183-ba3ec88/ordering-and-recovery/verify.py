"""Decode the 56 supplemental Forge traces and compare them to the recorded rows."""
import csv
import io
import re
import sys
import itertools
from pathlib import Path

OFFSET = 1800000000
REVS = ("ba3ec88", "9c6e8dd")
ORDER = itertools.product(REVS, ("REF", "G5"), (99, 100, 101, 104, 105, 106), ("refundFirst", "rejectFirst"))
READ = itertools.product(REVS, ((102,101),(102,102),(102,103),(103,102)))
NAMES = {"test_TP_order_%s_%s_%d_%s" % x for x in ORDER}
NAMES.update("test_TP_read_%s_G5_%d_%d" % (rev, exp, retry) for rev, (exp, retry) in READ)

def require(condition, msg):
    if not condition:
        raise SystemExit("Failed: " + msg)

def decode(log):
    require("238 tests passed, 0 failed, 0 skipped" in log, "suite result")
    require(len(set(re.findall(r"^\[PASS\] (\w+)\(\)", log, re.M))) == 238, "test count")
    entries = re.findall(r"^\[PASS\] (test_TP_\w+)\(\).*?\n(.*?)(?=^\[PASS\]|^Suite result:|\Z)", log, re.M | re.S)
    require(len(entries)==56 and {name for name, _ in entries}==NAMES, "unexpected test names")
    out = io.StringIO()
    write = csv.writer(out, lineterminator="\n").writerow
    write("case,revision,variant,step,tick,call,result,selector,status,escrow,provider,client,consumed,event_mask,allow_expires,reread_tick,reread_value".split(","))
    for name, record in sorted(entries):
        _, _, kind, rev, variant, v1, v2 = name.split("_")
        read = kind == "read"
        def items(tag, size):
            result = []
            for raw in re.findall(r"^  "+tag+r": 0x([0-9a-fA-F]+)\s*$", record, re.M):
                require(len(raw) == 64*size, name+" "+tag)
                result.append([int(raw[i:i+64],16) for i in range(0,len(raw),64)])
            return result
        codes, = items("CODES",6)
        reasons = dict(zip(codes, ("GateClosed","Wait","VerdictExpired","WrongStatus","HookRefused","CoreState")))
        extra = [""]*3
        if read:
            observed, = items("REREAD",3)
            retry, cutoff, expires = [v-OFFSET for v in observed]
            require((expires,retry,cutoff)==(int(v1),int(v2),105), name+" recovery metadata")
            extra = [expires,retry,cutoff]
        rows = items("OBS",10) if read else items("ORDER",9)
        require(len(rows)==(4 if read else 2), name+" call count")
        for idx, row in enumerate(rows,1):
            t, op, ok, reason, state, held, provider, client = row[:8]
            tick = t-OFFSET if read else t
            require(ok in (0,1) and (reason==0)==bool(ok), name+" return")
            result = "success" if ok else reasons[reason]
            status = {1:"Funded",2:"Submitted",3:"Completed",4:"Rejected",5:"Expired"}[state]
            call = {1:"gate.complete",2:"core.reject",3:"core.claimRefund"}[op]
            require(held+provider+client==100, name+" total held")
            write([name, rev, variant, idx, tick, call, result, "0x%08x"%(reason>>224), status, held, provider, client, row[8] if read else "", row[-1], *extra])
    return out.getvalue().encode("ascii")

if __name__ == "__main__":
    if len(sys.argv)!=2:
        raise SystemExit("Usage: python3 -IB verify.py forge.log")
    data = decode(Path(sys.argv[1]).read_text())
    require(data == Path(__file__).with_name("observations.csv").read_bytes(), "observations.csv differs")
    print("238 passed, 56 supplemental cases, 128 call observations match byte for byte")
