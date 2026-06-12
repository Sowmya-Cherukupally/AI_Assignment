import requests
import time

OPENALEX_BASE = "https://api.openalex.org"
COUNTRY_MAP = {"US":"US","USA":"US","CA":"CA","Canada":"CA","GB":"GB","UK":"GB","AU":"AU","DE":"DE","NL":"NL"}

def search_supervisors(research_interests, target_countries, max_per_interest=40):
    country_codes = list(set([COUNTRY_MAP.get(c, c) for c in target_countries]))
    all_authors = {}
    for interest in research_interests:
        print(f"  Searching OpenAlex: {interest}")
        try:
            r = requests.get(f"{OPENALEX_BASE}/works", params={"search":interest,"sort":"cited_by_count:desc","per-page":50,"select":"id,authorships,cited_by_count"}, timeout=15, headers={"User-Agent":"PhD-Shortlist-Builder/1.0"})
            r.raise_for_status()
            works = r.json().get("results", [])
            author_ids = []
            for work in works:
                for a in work.get("authorships", []):
                    if a.get("author_position") in ("first", "last"):
                        aid = (a.get("author") or {}).get("id", "")
                        if aid and aid not in all_authors:
                            author_ids.append(aid)
            found = 0
            for aid in author_ids[:80]:
                short_id = aid.split("/")[-1]
                try:
                    ar = requests.get(f"{OPENALEX_BASE}/authors/{short_id}", timeout=10, headers={"User-Agent":"PhD-Shortlist-Builder/1.0"})
                    if ar.status_code != 200:
                        continue
                    author = ar.json()
                    inst = author.get("last_known_institution") or {}
                    country = inst.get("country_code", "")
                    if not country_codes or not country or country in country_codes:
                        if aid not in all_authors:
                            author["_search_interest"] = interest
                            all_authors[aid] = author
                            found += 1
                    time.sleep(0.1)
                except Exception:
                    continue
            print(f"    Found {found} authors from {len(works)} papers")
            time.sleep(0.5)
        except Exception as e:
            print(f"  WARNING: Search failed for {interest}: {e}")
    result = list(all_authors.values())
    print(f"  Total raw authors: {len(result)}")
    return result
