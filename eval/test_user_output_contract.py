from views.company_research import format_company_research
from views.decline_response import format_decline_response
from views.interview_prep import format_interview_prep
from views.interview_questions import format_interview_questions


def _assert_user_contract(output: str):
    assert all(section in output for section in ("结果", "洞察", "行动"))
    assert not any(marker in output for marker in ("RUN_", "submit_", "NO_ACTION", "artifact_id", "Artifact Version"))


def test_interview_prep_output_uses_stable_chinese_contract_and_fallbacks():
    output = format_interview_prep({"company": "示例公司", "title": "AI 产品经理"}, {"job_focus": [], "risk_areas": [], "resume_questions": [], "preparation_items": []})
    _assert_user_contract(output)
    assert "岗位核心职责与已有项目经历" in output


def test_company_research_output_uses_stable_chinese_contract_and_fallbacks():
    output = format_company_research({"company": "示例公司", "title": "AI 产品经理"}, {"business_overview": "", "job_relevant_business": "", "ai_product_updates": [], "interview_relevance": [], "sources": []})
    _assert_user_contract(output)
    assert "已整理公开业务信息" in output


def test_decline_output_uses_stable_chinese_contract_without_internal_fields():
    output = format_decline_response({"company": "示例公司"}, {"detail": ""}, [])
    _assert_user_contract(output)
    assert "当前岗位优先级较低" in output


def test_question_capture_output_hides_session_and_question_ids():
    output = format_interview_questions({"round_label": "一面", "interview_session_id": "internal"}, [{"question_id": "internal-question", "question_text": "如何设计评测？", "answer_text": "先定义指标。"}])
    _assert_user_contract(output)
    assert "如何设计评测？" in output and "internal-question" not in output
