import json
from datetime import datetime,timezone
from pathlib import Path
from uuid import uuid4
from tools.load_state import load_state,state_paths
from harness.router import _valid_interview_prep
def submit_question_capture(state_dir:str|Path,session_id:str,questions:list[dict]):
 state=load_state(state_dir); session=next(x for x in state["interviews"] if x["interview_session_id"]==session_id); existing=[x for x in state["questions"] if x["interview_session_id"]==session_id]
 if existing:return existing
 job=next(x for x in state["jobs"] if x["job_id"]==session["job_id"]); candidate=state["candidate"]; app=next(x for x in state["applications"] if x["application_id"]==session["application_id"])
 valid_prep=next((x for x in state["artifacts"] if _valid_interview_prep(x,candidate,job,app,state["artifacts"])),None)
 prep_ids={q.get("prep_question_id") for q in valid_prep["content"]["resume_questions"]} if valid_prep else set()
 now=datetime.now(timezone.utc).isoformat(); saved=[]; known={x["question_id"]:x for x in state["questions"]}; batch_ids=[str(uuid4()) for _ in questions]
 for index,item in enumerate(questions):
  parent=item.get("parent_question_id") or (batch_ids[item["parent_question_index"]] if "parent_question_index" in item else None)
  if item.get("is_follow_up"):
   if not parent or parent not in known or known[parent]["interview_session_id"]!=session_id: raise ValueError("Follow-up parent must belong to current Interview Session")
  elif parent: raise ValueError("Main question must not have a parent")
  prepared=bool(item.get("prepared_before")); matched=item.get("matched_prep_question_id")
  if prepared and (not matched or matched not in prep_ids): raise ValueError("Prepared question must match current valid Interview Prep")
  if not prepared and matched: raise ValueError("Unprepared question must not have a Prep match")
  value={"question_id":batch_ids[index],"interview_session_id":session_id,"question_text":item["question_text"],"source_quote":item["source_quote"],"topic":item.get("topic","unknown"),"answer_text":item.get("answer_text"),"parent_question_id":parent,"is_follow_up":bool(item.get("is_follow_up")),"prepared_before":prepared,"matched_prep_question_id":matched,"created_at":now}
  if value["source_quote"] not in session["transcript_text"]: raise ValueError("Question source quote must originate from transcript")
  if value["answer_text"] and value["answer_text"] not in session["transcript_text"]: raise ValueError("Answer must originate from transcript")
  (state_paths(state_dir)["questions"]/f"{value['question_id']}.json").write_text(json.dumps(value,ensure_ascii=False),encoding="utf-8");saved.append(value);known[value["question_id"]]=value
 return saved
