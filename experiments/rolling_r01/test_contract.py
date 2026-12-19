"""Run from project root with .venv/bin/python -I -B -S experiments/rolling_r01/test_contract.py."""
import sys
import os
import unittest
import math
import errno
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import contract as c
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from experiments.discovery_d02.isolation import restrict

W, W2, W3 = c.WINDOWS
T, V, E = W.start, W.suffix, W.end
A = c.Toy
ROWS = [A("a", T-3, "x"), A("a", T-1, "x"), A("b", T-1, "y"),
        A("a", T, "y"), A("a", V, "y"), A("a", V, "y"),
        A("a", V+1, "x"), A("a", V+2, "cold"), A("new", V, "y")]


class Protocol(unittest.TestCase):
    def test_calendar(self):
        dates = [("2026-09-22","2026-10-06","2026-10-20"),
                 ("2026-10-06","2026-10-20","2026-11-03"),
                 ("2026-10-20","2026-11-03","2026-11-17")]
        for w, ds in zip(c.WINDOWS, dates, strict=True):
            self.assertEqual((w.start,w.suffix,w.end), tuple(map(c.epoch,ds)))

    def test_equal_times_never_split(self):
        self.assertEqual([W.phase(t) for t in (T-1,T,T,V-1,V,V,E-1,E)],
                         ["prefix","validation","validation","validation","suffix","suffix","suffix","outside"])

    def test_historical_boundary(self):
        self.assertEqual(W3.phase(c.epoch("2026-11-17")), "outside")
        self.assertRaises(ValueError,c.Window,W3.start+1,W3.suffix+1,W3.end+1)

    def test_expansion_and_overlap(self):
        self.assertEqual((W.phase(V),W2.phase(V),W3.phase(V)),("suffix","validation","prefix"))
        self.assertLess(len(c.prefix(ROWS,W)),len(c.prefix(ROWS,W2)))

    def test_arrival(self):
        rows = [A("a",T-1,"x",observed=T),A("b",T-1,"z",observed=T-1)]
        self.assertEqual(c.prefix(rows,W,True),[rows[1]])
        self.assertRaises(ValueError,c.prefix,ROWS,W,True)

    def test_donors_not_screened_on_lifetime(self):
        self.assertIn("msid:y",c.query(ROWS,W,"a","suffix")[1])
        self.assertEqual(len(c.prefix(ROWS,W)),3)

    def test_future_donor_never_changes_catalog(self):
        more = ROWS+[A("b",E,"cold"),A("b",T,"zzz")]
        self.assertEqual(c.query(more,W,"a","suffix"),c.query(ROWS,W,"a","suffix"))

    def test_time_local_alias_and_direct_priority(self):
        rows = [A("a",T-3,"x"),A("b",T-1,"x","one"),A("a",V,"x"),
                A("a",V+1,"x","two"),A("b",T,"x","two")]
        h,_,p,missing=c.query(rows,W,"a","suffix")
        self.assertEqual((h,p,missing),({"msid:x"},{"mbid:one"},{"mbid:two"}))
        self.assertEqual(c.prior_links(c.prefix(rows,W2)),{})

    def test_field_time_and_tie(self):
        rows=[A("a",T-1,"x",label="old",row=1),A("b",T-1,"x",label="new",row=2),
              A("b",T,"x",label="future"),A("a",T-1,"x",label=" ",row=3)]
        self.assertEqual(c.latest(c.prefix(rows[::-1],W),"msid:x"),"new")

    def test_wrong_snapshot_or_future_provenance(self):
        c.verify_snapshot(W,T,T-1,"a","a")
        for origin,t,h in [(V,T-1,"a"),(T,T,"a"),(T,T-1,"b")]:
            self.assertRaises(ValueError,c.verify_snapshot,W,origin,t,"a",h)

    def test_confidence_no_double_scaling(self):
        self.assertAlmostEqual(c.confidence(1),28.725887222397812)
        self.assertRaises(ValueError,c.confidence,0)

    def test_prefix_frozen_novel_binary(self):
        h,p,r,missing=c.query(ROWS,W,"a","suffix",True)
        self.assertEqual((h,p,r,missing),({"msid:x"},{"msid:y"},{"msid:y"},{"msid:cold"}))

    def test_repeat_allowed(self):
        self.assertEqual(c.query(ROWS,W,"a","suffix")[2],{"msid:x","msid:y"})

    def test_cold_user_and_unsupported(self):
        h,_,r,_=c.query(ROWS,W,"new","suffix")
        self.assertEqual((h,r),(set(),{"msid:y"}))
        self.assertIsNone(c.toy_metrics([1],set(),5))

    def test_common_denominators(self):
        arms={arm:c.query(ROWS,W,"a","suffix",True) for arm in c.ARMS}
        c.paired(arms)
        arms["als"]=c.query(ROWS,W,"a","suffix")
        self.assertRaises(ValueError,c.paired,arms)
        del arms["als"]
        self.assertRaises(ValueError,c.paired,arms)

    def test_fallback_and_unknown_index(self):
        c.validate_list([1,2],[False,True],{1,2},5)
        for ids,flags in [([2,2],[False,True]),([1,-1],[False,True]),([1,2],[True,False]),([1],[False])]:
            self.assertRaises(ValueError,c.validate_list,ids,flags,{1,2},5)

    def test_validation_only_and_ties(self):
        vals=[(a,T,"validation",V-1,0.4) for a in c.ARMS]
        self.assertEqual(c.validation_choice(W,vals[::-1]),"popularity")
        for origin,phase,t in [(T,"suffix",V),(T,"validation",V),(V,"validation",V-1)]:
            self.assertRaises(ValueError,c.validation_choice,W,vals[:-1]+[("hybrid",origin,phase,t,1)])

    def test_minimum_not_pooled(self):
        self.assertTrue(c.supported(100,100))
        self.assertFalse(c.supported(99,2000))
        self.assertFalse(c.supported(101,99))

    def test_metric_arithmetic(self):
        for k in (5,10,20):
            p,r,n,ap,hit=c.toy_metrics([9,3,8],{3,4},k)
            self.assertEqual((p,r,ap,hit),(1/k,0.5,0.25,1))
            self.assertAlmostEqual(n,1/(1+math.log2(3)))

    def test_cluster_weight(self):
        d=c.cluster_deltas([("a",1,1),("a",2,0),("b",1,0)])
        self.assertEqual(sum(d.values())/len(d),0.25)
        self.assertRaises(ValueError,c.cluster_deltas,[("a",1,1),("a",1,0)])

    def test_df_gates(self):
        self.assertEqual(c.idf_value(20,1),0)
        self.assertEqual(c.idf_value(20,20),0)
        self.assertAlmostEqual(c.idf_value(20,19),1+math.log(21/20))
        self.assertRaises(ValueError,c.idf_value,2,3)

    def test_duplicate_cluster_window(self):
        self.assertRaises(ValueError,c.cluster_deltas,[("u",1,1),("u",1,-1)])

    def test_synthetic_stop_counters(self):
        g=1<<30
        ok=[4*g,2*g,2*g,8*g,8*g,3600,3300,0,1]
        c.resource_gate(*ok)
        for i,step in enumerate([-1,1,1,-1,-1,1,1,1,1]):
            bad=ok.copy()
            bad[i]+=step
            self.assertRaises(ValueError,c.resource_gate,*bad)

    def test_ni_margins(self):
        self.assertTrue(c.ni_guard(0,0,True))
        self.assertFalse(c.ni_guard(0,-.00001,False))
        self.assertFalse(c.ni_guard(.01,-.0005,False))
        self.assertTrue(c.ni_guard(.1,-.0015,False))
        self.assertFalse(c.ni_guard(.1,-.0015,True))

    def test_quality_screen(self):
        self.assertTrue(c.gain_guard(0,.0005,.00001,.05))
        self.assertFalse(c.gain_guard(.1,.104,.001,.01))
        self.assertFalse(c.gain_guard(.001,.00149,.0001,.01))
        self.assertFalse(c.gain_guard(.01,.02,0,.01))
        self.assertFalse(c.gain_guard(.01,.02,.001,.051))

    def test_multiplicity(self):
        self.assertEqual(c.holm([.04]),[.04])
        self.assertEqual(c.holm([.05,.01,.02]),[.05,.03,.04])

    def test_open_blocked(self):
        with self.assertRaises(PermissionError) as exc:
            os.open("/dev/null",os.O_RDONLY)
        self.assertEqual(exc.exception.errno,errno.EPERM)


if __name__=="__main__":
    if sys.version_info[:3] != (3,12,9) or not sys.flags.isolated or not sys.flags.dont_write_bytecode:
        raise RuntimeError("Use the designated isolated interpreter")
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Protocol)
    restrict(decoding=True)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() and not result.skipped else 1)
