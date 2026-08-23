from eval.test_current_job_brief import _setup_complete_job
from tools.load_state import load_state
from tools.record_interview_invitation import record_interview_invitation
from tools.create_interview_session import create_interview_session
from tools.submit_question_capture import submit_question_capture
from schemas.artifact import Artifact
from tools.save_artifact import save_artifact
from uuid import uuid4
import pytest
def test_session_questions_are_transcript_grounded_and_idempotent(tmp_path):
 _setup_complete_job(tmp_path,status="applied"); app=load_state(tmp_path)["applications"][0];record_interview_invitation(tmp_path,app["application_id"])
 transcript="面试官：你如何设计评测？ 我：我会先定义准确率指标。 面试官：追问，如何处理 badcase？"
 session=create_interview_session(tmp_path,"job-brief",transcript,"一面")
 saved=submit_question_capture(tmp_path,session["interview_session_id"],[{"question_text":"如何设计评测","source_quote":"你如何设计评测？","topic":"evaluation","answer_text":"我会先定义准确率指标。","prepared_before":False},{"question_text":"如何处理 badcase","source_quote":"追问，如何处理 badcase？","is_follow_up":True,"parent_question_index":0,"prepared_before":False}])
 assert len(saved)==2 and saved[1]["parent_question_id"] == saved[0]["question_id"]
 assert create_interview_session(tmp_path,"job-brief",transcript,"一面")["interview_session_id"]==session["interview_session_id"]

def test_question_source_quote_must_be_verbatim(tmp_path):
 _setup_complete_job(tmp_path,status="applied"); app=load_state(tmp_path)["applications"][0];record_interview_invitation(tmp_path,app["application_id"])
 session=create_interview_session(tmp_path,"job-brief","面试官：请介绍项目。","一面")
 with pytest.raises(ValueError,match="source quote"):
  submit_question_capture(tmp_path,session["interview_session_id"],[{"question_text":"介绍项目","source_quote":"虚构问题","prepared_before":False}])

def _interviewing_session(tmp_path, transcript="面试官：请介绍项目。"):
 _setup_complete_job(tmp_path,status="applied"); app=load_state(tmp_path)["applications"][0];record_interview_invitation(tmp_path,app["application_id"])
 return create_interview_session(tmp_path,"job-brief",transcript,"一面")

def test_parent_negative_integrity_cases(tmp_path):
 first=_interviewing_session(tmp_path)
 parent=submit_question_capture(tmp_path,first["interview_session_id"],[{"question_text":"介绍项目","source_quote":"请介绍项目。","prepared_before":False}])[0]
 second=create_interview_session(tmp_path,"job-brief","面试官：另一个问题。","二面")
 with pytest.raises(ValueError,match="parent"):
  submit_question_capture(tmp_path,second["interview_session_id"],[{"question_text":"另一个问题","source_quote":"另一个问题。","is_follow_up":True,"parent_question_id":parent["question_id"],"prepared_before":False}])
 for item in [{"question_text":"介绍项目","source_quote":"请介绍项目。","is_follow_up":True,"prepared_before":False},{"question_text":"介绍项目","source_quote":"请介绍项目。","parent_question_id":parent["question_id"],"prepared_before":False},{"question_text":"介绍项目","source_quote":"请介绍项目。","is_follow_up":True,"parent_question_id":"missing","prepared_before":False}]:
  with pytest.raises(ValueError,match="parent"):
   submit_question_capture(tmp_path,create_interview_session(tmp_path,"job-brief",first["transcript_text"]+str(item),"一面")["interview_session_id"],[item])

def test_prepared_match_negative_integrity_cases(tmp_path):
 session=_interviewing_session(tmp_path)
 base={"question_text":"介绍项目","source_quote":"请介绍项目。"}
 with pytest.raises(ValueError,match="Prepared question"):
  submit_question_capture(tmp_path,session["interview_session_id"],[{**base,"prepared_before":True,"matched_prep_question_id":"foreign"}])
 with pytest.raises(ValueError,match="Unprepared question"):
  submit_question_capture(tmp_path,session["interview_session_id"],[{**base,"prepared_before":False,"matched_prep_question_id":"foreign"}])

def test_cross_job_prep_question_id_is_rejected(tmp_path):
 session=_interviewing_session(tmp_path); state=load_state(tmp_path)
 foreign_id="prep-from-other-job"
 save_artifact(tmp_path,Artifact(str(uuid4()),"interview_prep","other-job","other-app",1,"now",{}, {"resume_questions":[{"prep_question_id":foreign_id}]}))
 with pytest.raises(ValueError,match="Prepared question"):
  submit_question_capture(tmp_path,session["interview_session_id"],[{"question_text":"介绍项目","source_quote":"请介绍项目。","prepared_before":True,"matched_prep_question_id":foreign_id}])

def test_legacy_prep_without_ids_cannot_be_matched(tmp_path):
 session=_interviewing_session(tmp_path); state=load_state(tmp_path); job=state["jobs"][0]; app=state["applications"][0]; candidate=state["candidate"]
 jd=next(x for x in state["artifacts"] if x["artifact_type"]=="jd_analysis"); evidence=next(x for x in state["artifacts"] if x["artifact_type"]=="evidence_match"); resume=next(x for x in state["artifacts"] if x["artifact_type"]=="resume_suggestions")
 save_artifact(tmp_path,Artifact(str(uuid4()),"interview_prep",job["job_id"],app["application_id"],1,"now",{"candidate_version":candidate["version"],"job_version":job["version"],"jd_analysis_version":jd["version"],"evidence_match_version":evidence["version"],"resume_suggestions_version":resume["version"]},{"resume_questions":[{"question":"legacy"}]}))
 with pytest.raises(ValueError,match="Prepared question"):
  submit_question_capture(tmp_path,session["interview_session_id"],[{"question_text":"介绍项目","source_quote":"请介绍项目。","prepared_before":True,"matched_prep_question_id":"legacy"}])
