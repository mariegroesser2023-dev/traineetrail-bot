"""Tiny reusable 'team of agents' framework. Each Agent does ONE job and returns a Result.
Reuse for other projects: copy team/core.py, write your own agents, build a Team([...])."""
import json, time
from dataclasses import dataclass, field

@dataclass
class Result:
    ok: bool = True
    notes: list = field(default_factory=list)   # short plain-language messages
    data: dict = field(default_factory=dict)

class Agent:
    name = "agent"; job = "does one thing"
    blocking = True            # a failed blocking agent stops the item
    def run(self, item, ctx) -> Result:
        raise NotImplementedError

class Team:
    def __init__(self, agents, log=None):
        self.agents, self.log = agents, log
    def run(self, item, ctx=None):
        ctx = ctx if ctx is not None else {}
        report = []
        for a in self.agents:
            try: r = a.run(item, ctx)
            except Exception as e: r = Result(False, [f"crashed: {e}"]); 
            report.append({"agent": a.name, "ok": r.ok, "notes": r.notes})
            for n in r.notes: print(f"[{a.name}] {'OK' if r.ok else 'FAIL'}: {n}", flush=True)
            if not r.ok and a.blocking:
                self._save(item, report, False); return False, report
        self._save(item, report, True); return True, report
    def _save(self, item, report, ok):
        if not self.log: return
        try:
            with open(self.log, "a") as f:
                f.write(json.dumps({"t": time.strftime("%Y-%m-%d %H:%M"), "item": str(item)[:80], "ok": ok, "report": report}) + "\n")
        except Exception: pass
