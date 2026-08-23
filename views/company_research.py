def _update_text(item: object) -> str:
    if isinstance(item, str):
        return item
    if isinstance(item, dict):
        return item.get("title") or item.get("summary") or "已收录公开业务动态"
    return "已收录公开业务动态"


def format_company_research(job: dict, research: dict) -> str:
    """Render saved company research as a concise, job-scoped user response."""
    updates = [_update_text(item) for item in research.get("ai_product_updates", [])]
    relevance = research.get("interview_relevance", [])
    sources = [f"{item.get('publisher', '公开来源')}：{item.get('title', '相关资料')}" for item in research.get("sources", [])]
    lines = ["结果", f"公司调研｜{job['company']}｜{job['title']}", "", "洞察", research.get("business_overview") or "已整理公开业务信息。"]
    if research.get("job_relevant_business"):
        lines.append("与岗位相关：" + research["job_relevant_business"])
    if updates:
        lines.append("近期动态：" + "；".join(updates))
    if sources:
        lines.append("参考来源：" + "；".join(sources))
    lines.extend(["", "行动", *(relevance or ["结合该岗位职责，准备一项与公司业务相关的项目案例。"])])
    return "\n".join(lines)
