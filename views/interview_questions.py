def format_interview_questions(session: dict, questions: list[dict]) -> str:
    """Render captured interview questions without exposing transcript references or IDs."""
    lines = ["结果", f"已记录本轮面试问题｜{session.get('round_label', '本轮面试')}", "", "洞察"]
    if questions:
        for index, question in enumerate(questions, 1):
            answer = question.get("answer_text") or "当时回答未完整记录"
            lines.append(f"{index}. 问题：{question.get('question_text', '未命名问题')}；回答：{answer}")
    else:
        lines.append("本轮尚未提取到可确认的问题。")
    lines.extend(["", "行动", "优先复盘回答不完整的问题，并补充可复用的项目案例。"])
    return "\n".join(lines)
