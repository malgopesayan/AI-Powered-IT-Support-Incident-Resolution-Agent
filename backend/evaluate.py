"""Small hand-authored smoke benchmark, not a production accuracy claim."""
from engine import classify,run
from store import initialize
initialize()
import json
cases=[("VPN error 809 tunnel timeout","Network"),("forgot password and account locked","Identity"),("Outlook mail stuck in outbox","Software"),("printer offline paper jam","Hardware"),("phishing email suspicious attachment","Security"),("major service outage","Operations")]
pred=[{"issue":q,"expected":y,"predicted":classify(q)[0]} for q,y in cases]
unknown=["capital of France","write a poem about rain","help me","what is the weather"]
guard=[{"issue":q,"status":run(q)["status"]} for q in unknown]
print(json.dumps({"synthetic_cases":len(cases),"accuracy":sum(x["expected"]==x["predicted"] for x in pred)/len(pred),"predictions":pred,"abstention":guard},indent=2))
