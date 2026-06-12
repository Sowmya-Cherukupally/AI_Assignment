import json
import argparse
import os
from datetime import datetime
from pipeline.search import search_supervisors
from pipeline.verify import filter_supervisors, deduplicate_by_openalex_id
from pipeline.enrich import enrich_supervisor
from pipeline.rank import rank_supervisors


def build_shortlist(profile_path, output_dir):
    with open(profile_path, "r", encoding="utf-8") as f:
        student = json.load(f)

    print("=" * 50)
    print("  PhD SHORTLIST BUILDER")
    print("=" * 50)
    print(f"  Student  : {student['student_id']}")
    print(f"  Interests: {', '.join(student['research_interests'])}")
    print(f"  Countries: {', '.join(student['target_countries'])}")
    print("=" * 50)

    print("\n[Stage 1/4] Searching supervisors...")
    raw_authors = search_supervisors(
        research_interests=student["research_interests"],
        target_countries=student["target_countries"],
        max_per_interest=40
    )

    print("\n[Stage 2/4] Verifying PI status...")
    unique_authors = deduplicate_by_openalex_id(raw_authors)
    verified = filter_supervisors(unique_authors)

    print(f"\n[Stage 3/4] Enriching top {min(len(verified), 120)} supervisors...")
    enriched = []
    cap = min(len(verified), 120)
    for i, author in enumerate(verified[:cap]):
        print(f"  [{i+1}/{cap}]", end=" ")
        entry = enrich_supervisor(author, student)
        enriched.append(entry)

    print("\n[Stage 4/4] Ranking...")
    ranked, coverage = rank_supervisors(enriched, student)
    final = ranked[:200]

    tier_counts = {"reach": 0, "target": 0, "safety": 0}
    for s in final:
        tier_counts[s.get("tier", "target")] = tier_counts.get(s.get("tier", "target"), 0) + 1

    output = {
        "student_id": student["student_id"],
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "pipeline_version": "1.0.0",
        "total_supervisors": len(final),
        "tier_breakdown": tier_counts,
        "coverage_by_area": coverage,
        "supervisors": final
    }

    os.makedirs(output_dir, exist_ok=True)
    out_path = os.path.join(output_dir, f"{student['student_id']}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print("\n" + "=" * 50)
    print(f"  DONE — {len(final)} supervisors saved to {out_path}")
    print("=" * 50)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", default="sample_profiles/student_001.json")
    parser.add_argument("--output", default="sample_output")
    args = parser.parse_args()
    build_shortlist(args.profile, args.output)