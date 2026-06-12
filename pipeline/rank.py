def score_supervisor(supervisor):
    score = 0.0
    cited = supervisor.get("cited_by_count", 0)
    score += min(cited / 500.0, 1.0) * 40
    works = supervisor.get("works_count", 0)
    score += min(works / 100.0, 1.0) * 20
    papers = supervisor.get("evidence", {}).get("papers", [])
    grants = supervisor.get("evidence", {}).get("grants", [])
    score += min((len(papers) + len(grants)) * 5, 20)
    if supervisor.get("open_positions"):
        score += 20
    return round(score, 2)


def assign_tier(score):
    if score >= 72:
        return "reach"
    elif score >= 45:
        return "target"
    else:
        return "safety"


def ensure_coverage(ranked_supervisors, student_profile, min_per_area=5):
    interests = student_profile.get("research_interests", [])
    coverage = {interest: 0 for interest in interests}
    for s in ranked_supervisors:
        focus = s.get("research_focus", "")
        for interest in interests:
            if interest.lower() in focus.lower():
                coverage[interest] += 1
    for area, count in coverage.items():
        if count < min_per_area:
            print(f"  WARNING: Low coverage for {area}: only {count} supervisors")
    return coverage


def rank_supervisors(supervisors, student_profile):
    for s in supervisors:
        s["score"] = score_supervisor(s)
        s["tier"] = assign_tier(s["score"])
    supervisors.sort(key=lambda x: x["score"], reverse=True)
    for i, s in enumerate(supervisors):
        s["rank"] = i + 1
    coverage = ensure_coverage(supervisors, student_profile)
    return supervisors, coverage