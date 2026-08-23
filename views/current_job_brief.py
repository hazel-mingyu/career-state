"""Build and format the deterministic Current Job Brief projection."""

from typing import Any

from harness.router import _current_jd, _valid_evidence, _valid_resume, select_job
from schemas.current_job_brief import CurrentJobBrief


_STATUS_LABELS = {
    "preparing": "准备投递",
    "applied": "已投递",
    "interviewing": "面试中",
    "closed": "已结束",
}


def _latest_valid_evidence(state: dict[str, Any], job: dict[str, Any]) -> dict[str, Any] | None:
    candidate = state.get("candidate")
    if not candidate:
        return None
    valid = [
        artifact
        for artifact in state.get("artifacts", [])
        if _valid_evidence(artifact, candidate, job, state["artifacts"])
    ]
    return max(valid, key=lambda artifact: artifact["version"], default=None)


def _latest_valid_resume(
    state: dict[str, Any], job: dict[str, Any], application: dict[str, Any] | None
) -> dict[str, Any] | None:
    candidate = state.get("candidate")
    if not candidate or not application:
        return None
    valid = [
        artifact
        for artifact in state.get("artifacts", [])
        if _valid_resume(artifact, candidate, job, application, state["artifacts"])
    ]
    return max(valid, key=lambda artifact: artifact["version"], default=None)


def _advice(status: str | None, gaps: list[str]) -> tuple[list[str], str]:
    if status == "preparing":
        return (["完成定向简历修改并核对投递材料，再进行实际提交。"], "完成并提交本岗位的投递材料。")
    if status == "applied":
        interview_advice = "若收到面试邀约，优先准备现有证据不足项的说明。" if gaps else "若收到面试邀约，优先准备项目证据与岗位核心职责的对应关系。"
        return (["等待招聘反馈。", interview_advice], "等待招聘反馈；收到邀约后开始针对性面试准备。")
    if status == "interviewing":
        return (["围绕岗位核心职责和当前证据不足项准备项目案例。"], "优先完成本轮面试准备。")
    if status == "closed":
        return (["该岗位流程已结束；保留现有分析供后续相似岗位复用。"], "将精力投入仍在推进的岗位。")
    return (["尚未建立投递记录；可先根据现有匹配结果决定是否进入投递准备。"], "决定是否为该岗位创建投递准备。")


def build_current_job_brief(state: dict[str, Any], job_id: str | None = None) -> CurrentJobBrief:
    """Project one Job from valid state only; this function never routes or runs AI."""
    job = select_job(state, job_id)
    if job is None:
        raise ValueError("A Job must be explicitly selected to build a Current Job Brief")

    application = next((item for item in state.get("applications", []) if item["job_id"] == job["job_id"]), None)
    jd = _current_jd(state.get("artifacts", []), job)
    evidence = _latest_valid_evidence(state, job)
    resume = _latest_valid_resume(state, job, application)
    requirements = {item["requirement_id"]: item for item in (jd or {}).get("content", {}).get("requirements", [])}
    matches = (evidence or {}).get("content", {}).get("matches", [])

    strong = [match for match in matches if match["status"] == "Strong"]
    partial = [match for match in matches if match["status"] == "Partial"]
    insufficient = [match for match in matches if match["status"] in {"Missing", "Unsupported"}]
    strengths = [requirements[match["requirement_id"]]["description"] for match in strong if match["requirement_id"] in requirements]
    gaps = [requirements[match["requirement_id"]]["description"] for match in insufficient if match["requirement_id"] in requirements]
    resume_focus = [item["suggested_text"] for item in (resume or {}).get("content", {}).get("suggestions", [])]
    status = application["status"] if application else None
    advice, next_action = _advice(status, gaps)

    return CurrentJobBrief(
        company=job["company"],
        role=job["title"],
        application_status=status,
        strong_count=len(strong),
        partial_count=len(partial),
        evidence_insufficient_count=len(insufficient),
        top_strengths=strengths,
        top_gaps=gaps,
        resume_focus=resume_focus,
        current_stage_advice=advice,
        next_action=next_action,
    )


def format_current_job_response(brief: CurrentJobBrief) -> str:
    """Render the Phase-1 Result + Insight + Action contract without an LLM."""
    status = _STATUS_LABELS.get(brief.application_status, "尚未投递")
    lines = [
        "结果",
        f"{brief.company}｜{brief.role}",
        f"当前状态：{status}",
        "",
        "洞察",
        f"现有匹配结果：强匹配 {brief.strong_count} 项；部分匹配 {brief.partial_count} 项；证据不足 {brief.evidence_insufficient_count} 项。",
    ]
    if brief.top_strengths:
        lines.append("主要优势：" + "；".join(brief.top_strengths))
    if brief.top_gaps:
        lines.append("主要缺口：" + "；".join(brief.top_gaps))
    if brief.resume_focus:
        lines.append("可复用的简历重点：" + "；".join(brief.resume_focus))
    lines.extend(["", "行动", *brief.current_stage_advice, f"下一步：{brief.next_action}"])
    return "\n".join(lines)
