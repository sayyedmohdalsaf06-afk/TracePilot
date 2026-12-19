import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

record = {
  "id":"00000000-0000-0000-0000-000000000001","service":"slotsync",
  "problem":"Check whether the SlotSync workshop catalog is responding.",
  "status":"inconclusive","created_at":"2026-12-19T15:00:00Z","review":None,
  "report":{"summary":"The SlotSync workshop endpoint could not be reached.","possible_cause":None,
            "confidence":"low","uncertainty":"The cause remains unknown.","next_checks":["Check the service."],"evidence_ids":[1]},
  "steps":[{"evidence_id":1,"tool":"slotsync_workshop_probe","status":"completed",
            "duration_ms":None,"arguments":None,"result":{"status":"unreachable"}}],
  "agent_metadata":{"model":"test","prompt_version":"slotsync-v1","model_calls":1,
                    "duration_ms":42,"input_tokens":10,"output_tokens":5,
                    "report_origin":"backend_with_model_suggestions","error":None}}
runs=[]
connections=[]
def route_request(route):
 request=route.request
 path=request.url.split('/api',1)[-1]
 if path=="/investigations": data=runs
 elif path=="/connections" and request.method=="GET": data=connections
 elif path=="/connections" and request.method=="POST":
  data={"id":"local-1", **request.post_data_json}
  connections.append(data)
 elif path=="/connections/test": data={"status":"responding","http_status":200,"duration_ms":12}
 elif path=="/local-connections/local-1/collect":
  data={**record, "id":"local-run", "service":"endpoint", "problem":request.post_data_json["problem"],
        "status":"collected","report":None,"agent_metadata":None}
  runs.insert(0,data)
 elif path=="/improvements": data={"feedback": [], "proposals": [], "comparisons": []}
 elif path=="/demo/health": data={"status":"healthy","database":"healthy"}
 elif path=="/connections/slotsync/collect":
  req=request.post_data_json
  assert req["mode"]=="agent"
  runs.insert(0,record)
  data=record
 elif path.endswith("/review"):
  record["review"]={**request.post_data_json,"reviewed_at":"2026-12-19T15:01:00Z"}
  data=record
 else: raise Exception(path)
 route.fulfill(status=200,content_type="application/json",body=json.dumps(data))

with ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory="web/dist")) as server:
 Thread(target=server.serve_forever,daemon=True).start()
 with sync_playwright() as p:
  browser=p.chromium.launch()
  page=browser.new_page(viewport={"width":1440,"height":900})
  page.route("**/api/**",route_request)
  page.goto(f'http://127.0.0.1:{server.server_port}')
  page.get_by_role("button",name="New investigation").click()
  page.get_by_label("Evidence source").select_option("slotsync")
  page.get_by_role("button",name="Run investigation").click()
  page.get_by_text("The SlotSync workshop endpoint could not be reached.").wait_for()
  page.get_by_text("Evidence summary with Gemini-suggested checks").wait_for()
  page.get_by_text("Review",exact=True).click()
  page.get_by_text("supported",exact=True).click()
  page.get_by_label("Review notes").fill("Checked evidence.")
  page.get_by_text("Save review").click()
  page.get_by_text("Review saved").wait_for()
  page.get_by_text("Evaluation",exact=True).click()
  page.get_by_text("1 / 1",exact=True).first.wait_for()
  page.get_by_role("button",name="Connections",exact=True).click()
  assert page.get_by_label("Local endpoint").bounding_box()["width"] > 400
  page.get_by_label("Application name").fill("Local catalog")
  page.get_by_role("button",name="Test connection").click()
  page.get_by_text("Test: responding · HTTP 200 · 12 ms").wait_for()
  page.get_by_role("button",name="Save connection").click()
  page.get_by_text("Local catalog").wait_for()
  page.get_by_role("button",name="Collect evidence").click()
  page.get_by_text("Local endpoint",exact=False).first.wait_for()
  print("SlotSync dashboard workflow passed")
  browser.close()
 server.shutdown()
