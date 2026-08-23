from schemas.jd_analysis import JDAnalysis, Requirement


def run_mock(job: dict) -> JDAnalysis:
    """Offline-only fixed result used by the V0 demo and tests."""
    return JDAnalysis(job_id=job["job_id"], role_summary=f"Mock analysis for {job['title']}", requirements=[Requirement("req-product", "skill", "Product delivery experience", "high", "Evidence of shipped product work")])
