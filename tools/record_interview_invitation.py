from pathlib import Path
from tools.update_application_status import update_application_status
from tools.load_state import load_state
from harness.runner import get_next_task
def record_interview_invitation(state_dir: str | Path, application_id: str):
 state=load_state(state_dir); app=next((x for x in state["applications"] if x["application_id"]==application_id),None)
 if not app: raise ValueError("Application not found")
 if app["status"]=="applied":
  app=update_application_status(state_dir,application_id,"interviewing").to_dict()
  state=load_state(state_dir)
 elif app["status"]!="interviewing": raise ValueError("Interview invitation requires an applied Application")
 return {"application": app, "next_task": get_next_task(state, app["job_id"])}
