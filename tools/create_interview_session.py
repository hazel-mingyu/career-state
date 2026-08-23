import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from uuid import uuid4
from tools.load_state import ensure_state_dirs,load_state,state_paths
def create_interview_session(state_dir:str|Path,job_id:str,transcript_text:str,round_label="unknown"):
 state=load_state(state_dir); app=next((x for x in state["applications"] if x["job_id"]==job_id),None)
 if not app or app["status"]!="interviewing": raise ValueError("Interview Session requires an interviewing Application")
 fingerprint=hashlib.sha256((job_id+transcript_text).encode()).hexdigest()
 existing=next((x for x in state["interviews"] if x["fingerprint"]==fingerprint),None)
 if existing:return existing
 now=datetime.now(timezone.utc).isoformat(); value={"interview_session_id":str(uuid4()),"job_id":job_id,"application_id":app["application_id"],"round_label":round_label,"occurred_at":now,"transcript_text":transcript_text,"source_type":"user_transcript","created_at":now,"fingerprint":fingerprint}
 ensure_state_dirs(state_dir); (state_paths(state_dir)["interviews"]/f"{value['interview_session_id']}.json").write_text(json.dumps(value,ensure_ascii=False),encoding="utf-8");return value
