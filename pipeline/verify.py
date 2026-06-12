def is_likely_pi(author):
    works_count = author.get("works_count", 0)
    cited_by_count = author.get("cited_by_count", 0)
    if works_count < 8:
        return False, f"only {works_count} publications (likely student)"
    if cited_by_count < 100:
        return False, f"only {cited_by_count} citations (likely junior)"
    return True, "passes PI verification"

def deduplicate_by_openalex_id(authors):
    seen_ids = {}
    unique = []
    for author in authors:
        aid = author.get("id", "")
        if not aid:
            continue
        if aid not in seen_ids:
            seen_ids[aid] = author
            unique.append(author)
        else:
            existing = seen_ids[aid]
            existing_interest = existing.get("_search_interest", "")
            new_interest = author.get("_search_interest", "")
            if new_interest and new_interest not in existing_interest:
                existing["_search_interest"] = f"{existing_interest}, {new_interest}"
    print(f"  Deduplication: {len(authors)} -> {len(unique)} unique authors")
    return unique

def filter_supervisors(authors):
    verified = []
    filtered_out = []
    for author in authors:
        ok, reason = is_likely_pi(author)
        if ok:
            verified.append(author)
        else:
            filtered_out.append((author.get("display_name", "Unknown"), reason))
    print(f"  Verified PIs: {len(verified)}")
    print(f"  Filtered out: {len(filtered_out)}")
    for name, reason in filtered_out[:5]:
        print(f"    - {name}: {reason}")
    return verified
