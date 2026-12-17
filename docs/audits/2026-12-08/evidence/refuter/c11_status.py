from temporalcv.gates import ValidationReport, GateResult, GateStatus, run_gates, gate_theoretical_bounds, gate_suspicious_improvement
import numpy as np
skip1=gate_theoretical_bounds(0.5, np.arange(10.0)); skip2=gate_suspicious_improvement(0.5, 0.0)
print("gate statuses:", skip1.status, skip2.status)
rep=run_gates([skip1,skip2]); print("all-SKIP report.status =", repr(rep.status))
print("empty report.status =", repr(run_gates([]).status))
halt=GateResult(name="x",status=GateStatus.HALT,message="m")
r=run_gates([halt]); print("HALT report: status=%r type=%s; status==GateStatus.HALT -> %s; status=='HALT' -> %s; GateStatus.HALT.value=='HALT' -> %s"%(r.status,type(r.status).__name__, r.status==GateStatus.HALT, r.status=="HALT", GateStatus.HALT.value=="HALT"))
print("GateResult.status == 'HALT' ->", halt.status=="HALT", "(GateResult.status is an Enum, report.status is a str)")
print("GateStatus MRO:", GateStatus.__mro__)
