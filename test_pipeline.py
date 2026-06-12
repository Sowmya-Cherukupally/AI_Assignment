import json
import os
import sys

# ── Manual .env loader — no dotenv library needed ─────────────────────
def load_env():
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, value = line.split("=", 1)
                    os.environ[key.strip()] = value.strip()
        print("  .env loaded OK")
    else:
        print("  WARNING: .env not found — using system environment")

load_env()

# ── TEST 1: Groq API ──────────────────────────────────────────────────
def test_groq():
    print("\n" + "="*40)
    print("TEST 1: Groq API Connection")
    print("="*40)
    try:
        from groq import Groq
        key = os.getenv("GROQ_API_KEY")
        if not key:
            print("  ❌ GROQ_API_KEY is empty or not set")
            return False
        print(f"  Key found: {key[:8]}...")
        client = Groq(api_key=key)
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": "Say hello in one word"}],
            max_tokens=10
        )
        result = response.choices[0].message.content
        print(f"  ✅ Groq working! Response: {result}")
        return True
    except Exception as e:
        print(f"  ❌ Groq FAILED: {e}")
        return False


# ── TEST 2: OpenAlex API ──────────────────────────────────────────────
def test_openalex():
    print("\n" + "="*40)
    print("TEST 2: OpenAlex API Connection")
    print("="*40)
    try:
        import requests
        r = requests.get(
            "https://api.openalex.org/authors",
            params={
                "search": "neural signal processing",
                "filter": "last_known_institution.country_code:US",
                "per-page": 3
            },
            timeout=10
        )
        data = r.json()
        results = data.get("results", [])
        print(f"  ✅ OpenAlex working! Found {len(results)} authors")
        for a in results:
            print(f"     - {a.get('display_name')} | "
                  f"Works: {a.get('works_count')} | "
                  f"Citations: {a.get('cited_by_count')}")
        return True
    except Exception as e:
        print(f"  ❌ OpenAlex FAILED: {e}")
        return False


# ── TEST 3: Search Stage ──────────────────────────────────────────────
def test_search():
    print("\n" + "="*40)
    print("TEST 3: Search Stage")
    print("="*40)
    try:
        from pipeline.search import search_supervisors
        authors = search_supervisors(
            research_interests=["neural signal processing"],
            target_countries=["US"],
            max_per_interest=5
        )
        print(f"  ✅ Search working! Found {len(authors)} authors")
        if authors:
            a = authors[0]
            print(f"     Top result : {a.get('display_name')}")
            print(f"     Institution: {a.get('last_known_institution', {}).get('display_name')}")
            print(f"     Citations  : {a.get('cited_by_count')}")
        return True
    except Exception as e:
        print(f"  ❌ Search FAILED: {e}")
        return False


# ── TEST 4: Verify Stage ──────────────────────────────────────────────
def test_verify():
    print("\n" + "="*40)
    print("TEST 4: Verify Stage")
    print("="*40)
    try:
        from pipeline.verify import is_likely_pi, deduplicate_by_openalex_id

        fake_pi = {
            "id": "https://openalex.org/A123",
            "display_name": "Dr. Jane Smith",
            "works_count": 50,
            "cited_by_count": 2000,
            "last_known_institution": {
                "display_name": "MIT",
                "type": "education"
            }
        }
        ok, reason = is_likely_pi(fake_pi)
        print(f"  PI test    : {'✅ PASS' if ok else '❌ FAIL'} — {reason}")

        fake_student = {
            "id": "https://openalex.org/A456",
            "display_name": "John Doe",
            "works_count": 3,
            "cited_by_count": 12,
            "last_known_institution": {
                "display_name": "Stanford",
                "type": "education"
            }
        }
        ok2, reason2 = is_likely_pi(fake_student)
        print(f"  Student test: {'✅ PASS (correctly rejected)' if not ok2 else '❌ FAIL (should be rejected)'} — {reason2}")

        dupes = [fake_pi, fake_pi.copy(), fake_student]
        unique = deduplicate_by_openalex_id(dupes)
        print(f"  Dedup test : {'✅ PASS' if len(unique) == 2 else '❌ FAIL'} — {len(dupes)} → {len(unique)}")

        return True
    except Exception as e:
        print(f"  ❌ Verify FAILED: {e}")
        return False


# ── TEST 5: Enrich Stage ──────────────────────────────────────────────
def test_enrich():
    print("\n" + "="*40)
    print("TEST 5: Enrich Stage")
    print("="*40)
    try:
        from pipeline.enrich import get_recent_papers, generate_why_match

        test_id = "https://openalex.org/A5023888391"
        papers = get_recent_papers(test_id, max_papers=3)
        print(f"  Paper fetch: {'✅ ' + str(len(papers)) + ' papers found' if papers else '⚠️  No papers found'}")
        for p in papers:
            title = p.get('title', '')
            print(f"     - {title[:60]}{'...' if len(title)>60 else ''} ({p.get('year')})")

        fake_student = {
            "research_interests": ["neural signal processing", "brain-computer interfaces"],
            "education": [{
                "degree": "BTech",
                "field": "Biomedical Engineering",
                "institution": "IIT Hyderabad",
                "thesis": "EEG-based seizure detection using deep learning"
            }],
            "intro_call_summary": "Wants to work on BCI for motor rehabilitation"
        }

        why = generate_why_match("Dr. Test Professor", "MIT", papers, fake_student)
        print(f"\n  why_match preview:")
        print(f"  '{why[:200]}{'...' if len(why)>200 else ''}'")
        print(f"  Length check: {'✅ PASS' if len(why) > 50 else '❌ Too short'}")
        return True
    except Exception as e:
        print(f"  ❌ Enrich FAILED: {e}")
        return False


# ── TEST 6: Rank Stage ────────────────────────────────────────────────
def test_rank():
    print("\n" + "="*40)
    print("TEST 6: Rank Stage")
    print("="*40)
    try:
        from pipeline.rank import rank_supervisors

        fake_supervisors = [
            {
                "name": "High Impact Prof",
                "cited_by_count": 8000,
                "works_count": 200,
                "evidence": {"papers": [{"title": "p1"}, {"title": "p2"}], "grants": []},
                "open_positions": ["PhD position available"],
                "research_focus": "neural signal processing"
            },
            {
                "name": "Mid Impact Prof",
                "cited_by_count": 500,
                "works_count": 40,
                "evidence": {"papers": [{"title": "p1"}], "grants": []},
                "open_positions": [],
                "research_focus": "brain-computer interfaces"
            },
            {
                "name": "Low Impact Prof",
                "cited_by_count": 150,
                "works_count": 12,
                "evidence": {"papers": [], "grants": []},
                "open_positions": [],
                "research_focus": "computational neuroscience"
            }
        ]

        fake_student = {"research_interests": ["neural signal processing"]}
        ranked, coverage = rank_supervisors(fake_supervisors, fake_student)

        print(f"  Ranking results:")
        for s in ranked:
            print(f"     Rank {s['rank']}: {s['name']} | Score: {s['score']} | Tier: {s['tier']}")

        scores = [s["score"] for s in ranked]
        is_sorted = all(scores[i] >= scores[i+1] for i in range(len(scores)-1))
        print(f"\n  Sorted correctly : {'✅ PASS' if is_sorted else '❌ FAIL'}")
        print(f"  Tiers assigned   : {'✅ PASS' if all(s.get('tier') for s in ranked) else '❌ FAIL'}")
        return True
    except Exception as e:
        print(f"  ❌ Rank FAILED: {e}")
        return False


# ── TEST 7: Full Pipeline ─────────────────────────────────────────────
def test_full_pipeline():
    print("\n" + "="*40)
    print("TEST 7: Full Pipeline (mini run)")
    print("="*40)
    try:
        from run import build_shortlist

        mini_profile = {
            "student_id": "test_mini",
            "education": [{
                "degree": "BTech",
                "field": "Biomedical Engineering",
                "institution": "IIT Hyderabad",
                "gpa": "8.9/10",
                "thesis": "EEG-based seizure detection"
            }],
            "skills": ["Python", "PyTorch"],
            "research_interests": ["brain-computer interfaces"],
            "target_countries": ["US"],
            "target_intake": "Fall 2026",
            "publications": [],
            "intro_call_summary": "Wants to work on BCI for motor rehabilitation"
        }

        os.makedirs("sample_profiles", exist_ok=True)
        with open("sample_profiles/test_mini.json", "w", encoding="utf-8") as f:
            json.dump(mini_profile, f, indent=2)

        build_shortlist("sample_profiles/test_mini.json", "sample_output/")

        output_path = "sample_output/test_mini.json"
        if os.path.exists(output_path):
            with open(output_path, encoding="utf-8") as f:
                output = json.load(f)

            total = output.get("total_supervisors", 0)
            supervisors = output.get("supervisors", [])

            print(f"\n  Output file created  : ✅")
            print(f"  Total supervisors    : {total}")
            print(f"  Has tier breakdown   : {'✅' if output.get('tier_breakdown') else '❌'}")
            print(f"  Has coverage data    : {'✅' if output.get('coverage_by_area') else '❌'}")

            if supervisors:
                top = supervisors[0]
                print(f"\n  Top supervisor : {top.get('name')}")
                print(f"  Institution    : {top.get('institution')}")
                print(f"  Country        : {top.get('country')}")
                print(f"  Papers         : {len(top.get('evidence', {}).get('papers', []))}")
                why = top.get('why_match', '')
                print(f"  Why match      : '{why[:100]}{'...' if len(why)>100 else ''}'")

                required = ["name", "institution", "country", "evidence", "why_match", "tier", "rank"]
                missing = [f for f in required if not top.get(f)]
                print(f"\n  Required fields: {'✅ All present' if not missing else '❌ Missing: ' + str(missing)}")

        return True
    except Exception as e:
        print(f"  ❌ Full pipeline FAILED: {e}")
        import traceback
        traceback.print_exc()
        return False


# ── TEST 8: Output Validation ─────────────────────────────────────────
def test_output_validation():
    print("\n" + "="*40)
    print("TEST 8: Output Validation")
    print("="*40)

    output_path = "sample_output/test_mini.json"
    if not os.path.exists(output_path):
        print("  ⚠️  No output file — run test_full_pipeline first")
        return False

    with open(output_path, encoding="utf-8") as f:
        output = json.load(f)

    supervisors = output.get("supervisors", [])
    issues = []

    for i, s in enumerate(supervisors):
        papers = s.get("evidence", {}).get("papers", [])
        if not papers:
            issues.append(f"Supervisor {i+1} ({s.get('name')}) has no papers")

        why = s.get("why_match", "")
        if len(why) < 30:
            issues.append(f"Supervisor {i+1} ({s.get('name')}) has very short why_match")

        if s.get("rank") != i + 1:
            issues.append(f"Rank sequence broken at position {i+1}")

    if not issues:
        print(f"  ✅ All {len(supervisors)} entries passed validation")
    else:
        print(f"  Found {len(issues)} issues:")
        for issue in issues[:10]:
            print(f"     ⚠️  {issue}")

    scores = [s.get("score", 0) for s in supervisors]
    if scores:
        print(f"\n  Score range : {min(scores):.1f} — {max(scores):.1f}")
        print(f"  Avg score   : {sum(scores)/len(scores):.1f}")

    from collections import Counter
    tiers = [s.get("tier") for s in supervisors]
    print(f"  Tier counts : {dict(Counter(tiers))}")

    return len(issues) == 0


# ── Run all tests ─────────────────────────────────────────────────────
if __name__ == "__main__":
    results = {}
    results["Groq API"]      = test_groq()
    results["OpenAlex API"]  = test_openalex()
    results["Search stage"]  = test_search()
    results["Verify stage"]  = test_verify()
    results["Enrich stage"]  = test_enrich()
    results["Rank stage"]    = test_rank()
    results["Full pipeline"] = test_full_pipeline()
    results["Output valid"]  = test_output_validation()

    print("\n" + "="*40)
    print("  FINAL TEST SUMMARY")
    print("="*40)
    for name, passed in results.items():
        print(f"  {'✅ PASS' if passed else '❌ FAIL'}  {name}")

    total_pass = sum(results.values())
    print(f"\n  {total_pass}/{len(results)} tests passed")
    print("="*40)
