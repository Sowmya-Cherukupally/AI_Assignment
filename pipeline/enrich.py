import requests
import os
import time
from groq import Groq

client = Groq(api_key=os.getenv("GROQ_API_KEY"))
OPENALEX_BASE = "https://api.openalex.org"


def get_recent_papers(openalex_author_id, max_papers=5):
    short_id = openalex_author_id.split("/")[-1]
    params = {
        "filter": f"author.id:{short_id}",
        "sort": "publication_year:desc",
        "per-page": max_papers,
        "select": "title,doi,publication_year"
    }
    try:
        r = requests.get(
            f"{OPENALEX_BASE}/works",
            params=params,
            timeout=10,
            headers={"User-Agent": "PhD-Shortlist-Builder/1.0"}
        )
        r.raise_for_status()
        works = r.json().get("results", [])
        papers = []
        for w in works:
            doi = w.get("doi", "")
            title = w.get("title", "")
            if title:
                papers.append({
                    "title": title,
                    "year": w.get("publication_year"),
                    "url": doi if doi else ""
                })
        return papers
    except Exception as e:
        print(f"    Warning: Could not fetch papers: {e}")
        return []


def call_groq(prompt, max_tokens=300, retries=2):
    for attempt in range(retries):
        try:
            response = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=max_tokens,
                temperature=0.7
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            error_str = str(e).lower()
            if "rate_limit" in error_str or "429" in error_str:
                wait = 15 * (attempt + 1)
                print(f"    Rate limit hit. Waiting {wait}s...")
                time.sleep(wait)
            else:
                print(f"    Groq error: {e}")
                return None
    return None


def generate_why_match(professor_name, institution, papers, student_profile):
    if papers:
        paper_list = "\n".join([
            f"- \"{p['title']}\" ({p['year']})"
            for p in papers[:3] if p.get("title")
        ])
    else:
        paper_list = "No recent papers found"

    interests = ", ".join(student_profile.get("research_interests", []))
    edu = student_profile["education"][0]

    prompt = f"""You are helping a PhD applicant personalise their outreach email.

PROFESSOR: {professor_name}
INSTITUTION: {institution}
THEIR RECENT PAPERS:
{paper_list}

STUDENT BACKGROUND:
- Degree: {edu.get("degree")} in {edu.get("field")} from {edu.get("institution")}
- Thesis: {edu.get("thesis", "Not specified")}
- Research interests: {interests}
- Goal: {student_profile.get("intro_call_summary", "")}

Write a 2-3 sentence why_match that mentions ONE specific paper, connects to ONE aspect of the student background, and avoids generic phrases.
Output ONLY the why_match paragraph."""

    result = call_groq(prompt, max_tokens=250)
    if result:
        return result
    interest = student_profile.get("research_interests", ["research"])[0]
    return f"Professor {professor_name} works in {interest} which relates to the student background in {edu.get('field')}."


def check_domain_match(paper_title, student_interests):
    if not paper_title:
        return True
    prompt = f"""Student research areas: {", ".join(student_interests)}
Paper title: "{paper_title}"
Is this paper in the same scientific domain as the student research areas? Reply YES or NO only."""
    result = call_groq(prompt, max_tokens=5)
    if result:
        return "YES" in result.upper()
    return True


def enrich_supervisor(author, student_profile):
    name = author.get("display_name", "Unknown")
    inst_info = author.get("last_known_institution", {})
    institution = inst_info.get("display_name", "Unknown Institution")
    country = inst_info.get("country_code", "")

    print(f"  Enriching: {name}")
    papers = get_recent_papers(author["id"])
    time.sleep(0.3)

    if papers:
        check_domain_match(papers[0].get("title", ""), student_profile.get("research_interests", []))
        time.sleep(1.5)

    why_match = generate_why_match(name, institution, papers, student_profile)
    time.sleep(2)

    return {
        "name": name,
        "openalex_id": author.get("id", ""),
        "institution": institution,
        "institution_type": inst_info.get("type", ""),
        "country": country,
        "email": None,
        "research_focus": author.get("_search_interest", ""),
        "cited_by_count": author.get("cited_by_count", 0),
        "works_count": author.get("works_count", 0),
        "evidence": {"papers": papers, "grants": []},
        "why_match": why_match,
        "open_positions": [],
        "tier": None,
        "rank": None,
        "score": None
    }
