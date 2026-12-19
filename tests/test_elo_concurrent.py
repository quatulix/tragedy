"""Check that the Windows league pools can append to the same history safely."""
import json
from multiprocessing import get_context
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tools"))
import elo_history as history


def writer(path, row, gate):
    render=history.timeline

    def slow(*args):
        # Keep the read/modify/write window open during concurrent publication.
        time.sleep(0.1+0.05*int(row["evidence"][0]["run"][-1]))
        return render(*args)

    with patch.object(history,"timeline",slow):
        gate.wait(30)
        history.update([row],path)


def concurrent_check():
    data=json.loads(history.REFERENCE.read_bytes())
    # Only use a temporary history. Each worker has a different match set.
    def sample(index):
        rows=[dict(run="example"+str(index),map="Gamma",opponent=enemy,score=seat-1,
                   number=seat,seat=seat,log=f"{index}/{enemy}/{seat}",
                   time=f"2026-12-17T01:00:0{index}+01:00")
              for enemy in ("Cobra","Nexus") for seat in (1,2)]
        return history.estimate(data,"partial","a"*64,rows)
    points=[sample(i) for i in range(1,5)]
    ctx=get_context("spawn")
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/"history.json"
        gate=ctx.Barrier(len(points))
        processes=[ctx.Process(target=writer,args=(path,pt,gate)) for pt in points]
        for process in processes:
            process.start()
        for process in processes:
            process.join(60)
            if process.exitcode!=0:
                raise RuntimeError(f"History writer failed ({process.exitcode})")
        result=json.loads(path.read_bytes())
        expected=history.timeline(points,result["settings"])
        return dict(writers=len(points),retained=len(result["benchmarks"]),
                    chronological=result["benchmarks"]==points,
                    svg_matches=path.with_suffix(".svg").read_text(encoding="utf-8")==expected)


class ConcurrentHistoryTest(unittest.TestCase):
    def test_interleaved_writers_retain_every_measurement(self):
        actual=concurrent_check()
        self.assertEqual(actual,dict(writers=4,retained=4,chronological=True,svg_matches=True))


if __name__=="__main__":
    print(json.dumps(concurrent_check()))
