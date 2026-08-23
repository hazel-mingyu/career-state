def format_interview_prep(job: dict, prep: dict) -> str:
    """Render a persisted Interview Prep without exposing its internal references."""
    focus = "；".join(prep.get("job_focus", [])) or "岗位核心职责与已有项目经历"
    risks = [item.get("risk", "需进一步准备的岗位要求") for item in prep.get("risk_areas", [])]
    questions = [item.get("question", "围绕已有经历准备追问") for item in prep.get("resume_questions", [])]
    actions = [item.get("text", "完成本轮面试准备") for item in prep.get("preparation_items", [])]
    lines = ["结果", f"面试准备｜{job['company']}｜{job['title']}", "", "洞察", f"本轮重点：{focus}。"]
    if risks:
        lines.append("需要重点准备：" + "；".join(risks))
    if questions:
        lines.append("可能被追问：" + "；".join(questions))
    lines.extend(["", "行动", *(actions or ["先梳理与岗位核心职责最相关的项目案例。"])])
    return "\n".join(lines)
