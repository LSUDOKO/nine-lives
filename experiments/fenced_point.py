"""Restore a disposable VM from Virtax memory and replay an acknowledged queue suffix."""
import argparse
import json
from pathlib import Path
import sqlite3
import time
from prove.lab import address, made, vx

CLIENT = """
import http.client, sys
conn = http.client.HTTPConnection(sys.argv[1], 7000, timeout=10)
conn.request('POST', '/', sys.argv[2])
print(conn.getresponse().read().decode())
"""


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


class Journal:
    """One durable writer outside the VM. A lost create response never authorizes a second create."""
    def __init__(self, file):
        self.db = sqlite3.connect(file, timeout=5)
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS state(id INTEGER PRIMARY KEY CHECK(id=1), phase TEXT, epoch INTEGER);
            INSERT OR IGNORE INTO state VALUES(1,'active',1);
            CREATE TABLE IF NOT EXISTS commands(seq INTEGER PRIMARY KEY, value INTEGER);
        """)

    def append(self, epoch, seq, value):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            phase, generation = self.db.execute("SELECT phase,epoch FROM state").fetchone()
            require(phase == "active" and epoch == generation, "stale writer")
            require(seq == len(self.history())+1, "out of order")
            self.db.execute("INSERT INTO commands VALUES(?,?)",(seq,value))

    def history(self):
        return [list(row) for row in self.db.execute("SELECT * FROM commands ORDER BY seq")]

    def transition(self, phase, epoch):
        new, step = {"active":("frozen",1), "frozen":("creating",0),
                     "creating":("validating",0), "validating":("active",0)}[phase]
        with self.db:
            cursor = self.db.execute("UPDATE state SET phase=?,epoch=epoch+? WHERE phase=? AND epoch=?",
                                     (new,step,phase,epoch))
            require(cursor.rowcount == 1,"stale transition")


def info(vm):
    return json.loads(vx("machine","get",vm,"--json"))


def restore(journal, original, disk, point, target, net):
    require(info(original)["phase"] == "stopped", "source still owns VM")
    journal.transition("frozen",2)
    replica = made("machine","create",disk,"--point",point,"--name","recovered","--net",f"eth0={net}","--wait",
                   *(["--on",target] if target else []))
    journal.transition("creating",2)
    return replica


def run(args, report):
    journal = Journal(args.directory/"journal.sqlite")
    net = made("network","create","--name","witness")
    disk = made("disk","from-image","docker.io/library/python:3.13-alpine","--name","source")
    vx("disk","wait",disk)
    other = made("disk","copy",disk,"--name","observer")
    vx("disk","wait",other)
    def create(d,name,on,*cmd):
        return made("machine","create",d,"--name",name,"--cpus","1","--memory","256M",
                    "--net",f"eth0={net}","--wait",*(["--on",on] if on else []),"--",*cmd)
    source = create(disk,"source",args.source,"python3","-c",Path(__file__).with_name("point_guest.py").read_text())
    observer = create(other,"observer",args.target,"sleep","infinity")
    report.update(source=source,observer=observer,origin=info(source)["on"])
    def request(ip,key,value,status,expected):
        token, seen, ledger = json.loads(vx("machine","exec",observer,"--","python3","-c",CLIENT,
                                           ip,json.dumps([key,value])))
        require(token and token==report.setdefault("token",token) and seen==status and ledger==expected,
                f"bad response at {key}")
    ip = address(source)
    for i in range(1,7):
        journal.append(1,i,i*17)
        request(ip,i,i*17,"applied",journal.history())
        if i==3:
            point = made("machine","capture",source,"--name","checkpoint")
            report["point"]=point
            vx("point","wait",point)
    details=json.loads(vx("point","get",point,"--json"))
    boot=details["disks"][0]["disk"]
    copy=made("disk","copy",boot,"--name","copy")
    vx("disk","wait",copy)
    journal.transition("active",1)
    try:
        restore(journal,source,copy,point,args.target,net)
    except RuntimeError as error:
        require(str(error)=="source still owns VM","wrong refusal")
        report["refused_live"]=True
    else:
        raise RuntimeError("unsafe restore")
    vx("machine","stop",source,"--force","--wait")
    replica=restore(journal,source,copy,point,args.target,net)
    # Point restores require an explicit network attachment.
    report.update(restored=replica,destination=info(replica)["on"])
    require(replica!=source and (not args.target or report["destination"]==args.target
            and report["origin"]==args.source),"wrong placement")
    ip=address(replica)
    history=journal.history()
    request(ip,0,0,"read",history[:3])
    for i,value in history[3:]:
        request(ip,i,value,"applied",history[:i])
        if i==4:
            journal.db.close()
            journal=Journal(args.directory/"journal.sqlite")
            request(ip,i,value,"duplicate",journal.history()[:i])
    request(ip,6,999,"conflict",history)
    journal.transition("validating",2)
    journal.append(2,7,119)
    request(ip,7,119,"applied",journal.history())
    report.update(entries=journal.history(),passed=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("directory",type=Path)
    parser.add_argument("--source")
    parser.add_argument("--target")
    args=parser.parse_args()
    if bool(args.source)!=bool(args.target) or args.source and args.source==args.target:
        parser.error("specify two different workers or neither")
    args.directory.mkdir()
    report={"passed":False}
    try:
        run(args,report)
    finally:
        (args.directory/"report.json").write_text(json.dumps(report,indent=2))
