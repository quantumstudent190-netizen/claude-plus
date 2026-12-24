"""python test_report_due.py"""
import json
from report_due import due

U = lambda t: json.dumps({"type": "user", "message": {"content": t}}); T = lambda n, **i: json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": n, "input": i}]}}); P = lambda *s: T("mcp__ccd_turn__update_plan", items=[{"content": c, "status": x} for c, x in s])
W = [T("Bash", command="x")] * 6; R = T("mcp__visualize__show_widget", title="x", widget_code="<script>pstatus({})"); D = P(("a", "completed"), ("b", "completed"))
for want, L in ((1, [U("do"), *W, D]), (1, [U("do"), P(("a", "in_progress"), ("b", "pending")), *W, T("mcp__ccd_turn__update_plan", advance=True)]), (0, [U("do"), *W, D, R]), (1, [U("do"), *W, D, R, U("more"), *W, D]), (0, [U("why?")]), (0, [U("do"), *W]), (0, [U("do"), *W, P(("a", "completed"), ("[Waiting] b", "pending"))]),
                (0, [U("do"), W[0], D]), (0, [U('<scheduled-task name="x">'), *W, D]), (0, [U("do"), *W, D, json.dumps({"type": "assistant", "isApiErrorMessage": True, "message": {"content": []}})]), (0, [U("do"), *W, P(("a", "in_progress"), ("b", "pending"))]), (0, ["broken", '{"tool_use"'])): assert due(L) == bool(want), (want, L[-1][:200])
print("ok, 12 cases")
