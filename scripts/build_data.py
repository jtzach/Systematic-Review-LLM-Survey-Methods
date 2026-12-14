"""Build the public evidence catalogue and provenance graph, without network access.

Import an authored review ledger once with --import-source PATH. Subsequent builds
use the checked-in, allowlisted assessment snapshot. Downloaded paper text, bulk
abstracts, local file paths, and credentials are deliberately not imported.
"""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SNAPSHOT = DATA / "source_assessments.json"
YEAR_METADATA = DATA / "year_metadata.json"
REVIEW_PROGRESS = DATA / "review_progress.json"
SOURCE_CUTOFF = "2026-11-10"
WEBSITE_REVISION = "2026-12-13"

# These authored exclusion rationales explicitly identify nontransport tasks.
# This override corrects the otherwise misleading word "transportation" in
# phrases such as "no transportation application". It changes browsing only.
NONTRANSPORT_EXCLUSION_IDS = {
    "REC002214", "REC000141", "REC000212", "REC000780", "REC001186",
    "REC002489", "REC006803", "REC009964", "REC000694", "REC000626",
    "REC001207", "REC001241", "REC003783", "REC005241", "REC005244",
    "REC006344", "REC006347", "REC006382", "REC003419", "REC003856",
    "REC003500", "REC003709", "NEW003573", "NEW003312", "NEW004418",
    "NEW003447", "NEW004192", "NEW004605", "NEW004260", "NEW003340",
    "NEW004365", "NEW004415", "NEW004430", "REC009014", "REC009517",
    "REC003366", "REC005921", "REC009796",
}


def item(id, label, description):
    return {"id": id, "label": label, "description": description}


TAXONOMY = {
    "domains": [
        item("travel-activity", "Travel & activity", "Travel choices, mobility histories, daily activities, and transportation preferences."),
        item("road-user", "Road-user behavior", "Driver, pedestrian, cyclist, and road-interaction responses."),
        item("transport-service", "Transport service", "Passenger dialogue, service experience, and transport-specific subjective responses."),
        item("evacuation", "Evacuation", "Evacuation decisions and movement; indoor-only contexts remain separately qualified."),
        item("other-unresolved", "Other / unresolved", "Adjacent domains or records whose transportation application is not established."),
    ],
    "methods": [
        item("profile-prompting", "Profile prompting", "Person attributes, goals, traits, or a written profile are supplied in a prompt."),
        item("history-conditioning", "History conditioning", "Prior observations or an agent's own history enter the model context. Their provenance must be distinguished."),
        item("retrieval", "Retrieval & memory", "Relevant examples, profiles, or memories are selected for the task."),
        item("learned-representations", "Learned representations", "Embeddings, adapters, fine-tuning, or other learned person representations are described."),
        item("multi-agent", "Interacting agents", "Multiple agents coordinate, negotiate, critique, or exchange information."),
        item("hybrid-prediction", "Hybrid prediction", "Generated person-related representations or responses contribute to a separate predictor or simulator."),
    ],
    "personaSources": [
        item("authored-profiles", "Authored profiles", "Profiles, archetypes, goals, or traits are constructed by researchers."),
        item("demographic-profiles", "Demographic profiles", "Person descriptions include demographic or socioeconomic characteristics."),
        item("observed-history", "Observed history", "The assessment describes behavior or mobility observations linked to people."),
        item("inferred-preferences", "Inferred preferences", "Preferences, attitudes, or profiles are inferred or learned from other information."),
        item("own-agent-memory", "Own-agent memory", "A synthetic agent is conditioned on its own earlier actions or responses."),
        item("human-derived-profiles", "Human-derived profiles", "Profiles or demonstrations draw on human surveys, participants, or observations."),
    ],
    "statuses": [
        item("eligible-recommendation", "Provisionally eligible", "AI-assisted eligible recommendation; includes core, boundary, and minimal-history strata. Not final inclusion."),
        item("excluded-recommendation", "Exclusion recommendation", "AI-assisted exclusion under the transportation review's scope; not a judgment of research quality."),
        item("awaiting-fulltext", "Full text pending", "Complete target text or eligibility assessment remains unavailable or unfinished."),
        item("uncertain", "Eligibility uncertain", "The available evidence does not settle the current scope or mechanism criteria."),
        item("contextual", "Contextual evidence", "Kept as adjacent context rather than core transportation-behavior evidence."),
    ],
    "scopes": [
        item("core", "Core recommendation", "Provisionally eligible substantive person conditioning under the current review protocol."),
        item("boundary", "Boundary response", "Service, subjective, preference-inference, attitude, or fictional activity responses require separate interpretation."),
        item("minimal-history", "Minimal own-agent history", "Own-agent memory is kept separate from observed human histories."),
        item("contextual", "Contextual", "Adjacent evidence retained outside the core synthesis."),
        item("not-eligible", "Outside current scope", "Excluded under the current transportation protocol; this is not an independent quality appraisal."),
        item("unresolved", "Unresolved", "Eligibility or scope has not been settled."),
    ],
}

# Only author-created extraction/assessment fields are retained. The source ledger
# also contains downloaded-file paths and retrieval metadata that are not public.
ASSESSMENT_FIELDS = {
    "title", "primary_title", "year", "authors", "doi", "related_doi", "source",
    "source_url", "source_urls", "assessed_version", "version", "publication",
    "eligibility_recommendation", "eligibility", "ai_eligibility_recommendation",
    "eligibility_reason", "reason", "reason_code", "read_depth", "source_read_status",
    "retrieval_status", "assessment_stage", "methods_prompt_figure_locations", "locators",
    "methods", "mechanism", "person_conditioning", "persona_origin", "person_grounding",
    "llm", "modeled_response", "outputs", "sample", "human_benchmark", "validation",
    "checked_claims_and_corrections", "checked_claims", "checked_outcomes", "corrections",
    "appraisal", "limitations", "missing_evidence", "remaining", "contextual_role",
    "scope_of_verification", "verification_date", "verification_method",
    "human_verification_pending", "human_decision", "numerical_synthesis_cleared",
    "fulltext_status", "attempt_summary", "fulltext_eligibility_basis", "key_result",
}


def clean(value):
    if isinstance(value, dict):
        return {str(k): clean(v) for k, v in value.items() if not re.search(r"path|local_file|cached|credential|secret|api_key", str(k), re.I)}
    if isinstance(value, list):
        return [clean(v) for v in value]
    if isinstance(value, str):
        value = re.sub(r"\b[A-Za-z]:[\\/][^\r\n;]*", "[local path omitted]", value)
        value = re.sub(r"AI4T_Persona_Review[\\/][^\s,;]+", "[local path omitted]", value)
        return value.strip()
    return value


def flatten(value):
    if value is None:
        return []
    if isinstance(value, dict):
        return [f"{key.replace('_', ' ').capitalize()}: {text}" for key, val in value.items() for text in flatten(val)]
    if isinstance(value, list):
        return [text for v in value for text in flatten(v)]
    return [str(value)] if str(value).strip() else []


def unique(values):
    return list(dict.fromkeys(v for v in values if v))


def public_url(value):
    if not isinstance(value, str):
        return None
    value = value.strip()
    parsed = urlsplit(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.username or parsed.password:
        return None
    if re.search(r"(?:token|api[_-]?key|password|signature)=", parsed.query, re.I):
        return None
    return value


def import_source(path):
    raw_bytes = Path(path).read_bytes()
    original = json.loads(raw_bytes)
    rows = []
    for record in original["records"]:
        assessment = record["selected_assessment"]
        evidence = assessment.get("evidence_record") or {}
        rows.append({
            "id": record["report_family_id"], "title": clean(record["title"]),
            "eligibleRecommendation": bool(record["fulltext_eligible_recommendation"]),
            "originalDecision": assessment.get("decision"),
            "sourceUrl": public_url(assessment.get("source")),
            "version": clean(assessment.get("version")),
            "assessmentId": assessment.get("assessment_id"),
            "assessment": clean({k: v for k, v in evidence.items() if k in ASSESSMENT_FIELDS}),
            "familyLinkageStatus": clean(record.get("family_linkage_status")),
            "otherAssessmentCount": len(record.get("other_assessments", [])),
        })
    snapshot = {
        "metadata": {
            "description": "Allowlisted author-created assessment notes; no source PDFs, full paper text, or bulk abstracts.",
            "sourceName": "evidence_catalog.json", "sourceSha256": hashlib.sha256(raw_bytes).hexdigest(),
            "sourceCutoff": SOURCE_CUTOFF, "sourceStatus": original.get("status"),
            "recordCount": len(rows), "humanVerified": 0,
        }, "records": rows,
    }
    write_json(SNAPSHOT, snapshot)


def source_identity(url, version_text=""):
    """Normalize source access format, retaining any recorded arXiv version."""
    if not public_url(url):
        return None
    decoded = unquote(url)
    arxiv = re.search(r"arxiv\.org/(?:abs|pdf|html)/(\d{4}\.\d{4,5})(v\d+)?", decoded, re.I)
    if arxiv:
        base, version = arxiv.groups()
        if not version:
            recorded = re.search(re.escape(base) + r"(v\d+)", version_text, re.I) or re.search(r"\b(v\d+)\b", version_text, re.I)
            version = recorded.group(1).lower() if recorded else None
        return f"arxiv:{base}:{version or 'unspecified'}"
    doi = doi_for({}, [url])
    if doi:
        return "doi:" + doi.lower()
    parts = urlsplit(url)
    return parts.scheme.lower() + "://" + parts.netloc.lower() + parts.path.rstrip("/")


def import_year_metadata(bibliography_path, provenance_path):
    """Join explicit reference years only by ID and the assessed source version."""
    snapshot = json.loads(SNAPSHOT.read_text(encoding="utf8"))
    bibliography_bytes = Path(bibliography_path).read_bytes()
    provenance_bytes = Path(provenance_path).read_bytes()
    bibliography = {}
    for block in re.split(r"(?=@\w+\{)", bibliography_bytes.decode("utf8")):
        key = re.match(r"@\w+\{([^,]+),", block)
        if key:
            bibliography[key.group(1)] = dict(re.findall(r"^\s*(\w+)\s*=\s*\{(.*)\},?\s*$", block, re.M))
    provenance = {r["group_id"]: r for r in json.loads(provenance_bytes)["records"]}
    matched, skipped = {}, []
    for row in snapshot["records"]:
        key = "AI4T_" + row["id"]
        bib = bibliography.get(key)
        if not bib or not re.fullmatch(r"\d{4}", bib.get("year", "")):
            continue
        e = row["assessment"]
        version = row.get("version") or e.get("assessed_version") or e.get("version") or ""
        row_url = row.get("sourceUrl") or public_url(e.get("source")) or public_url(e.get("source_url"))
        assessed_id = source_identity(row_url, version)
        reference_id = source_identity(bib.get("url"), bib.get("note", ""))
        if not assessed_id or assessed_id != reference_id:
            skipped.append({"id": row["id"], "bibkey": key, "reason": "Assessed source/version does not exactly match the bibliography reference."})
            continue
        year = int(bib["year"])
        origin = provenance.get(row["id"])
        origin_matches = bool(origin and origin.get("year") == year and source_identity(origin.get("assessed_source"), str(origin.get("assessed_version", "")) + " " + str(origin.get("arxiv", ""))) == assessed_id)
        matched[row["id"]] = {
            "year": year, "bibkey": key, "sourceIdentity": assessed_id,
            "sourceUrl": row_url, "assessedVersion": version,
            "basis": "Exact catalogue ID/bibliography key and matching assessed source/version; explicit bibliography year, not inferred from an identifier.",
            "metadataVerification": origin.get("metadata_verification") if origin_matches else "Matched existing assessed-version bibliography entry; no new source retrieval.",
            "primaryHeaderMetadataMatched": origin_matches,
            "humanVerificationPending": True,
        }
    write_json(YEAR_METADATA, {
        "metadata": {"description": "Explicit years joined to the same assessed report version. A year describes that cited version, not necessarily a later journal publication.", "sourceCutoff": SOURCE_CUTOFF, "bibliographySha256": hashlib.sha256(bibliography_bytes).hexdigest(), "referenceProvenanceSha256": hashlib.sha256(provenance_bytes).hexdigest(), "matchingRule": "Exact AI4T_ID key plus equal normalized source identity, preserving arXiv versions."},
        "records": matched, "unmatchedReferences": skipped,
    })
    print(json.dumps({"referenceYearMatches": len(matched), "unmatchedReferenceVersions": len(skipped)}))


def import_review_progress(screening_summary_path, screening_records_path, assessment_path):
    """Publish count-only progress after checking the actual decision records."""
    paths = [Path(screening_summary_path), Path(screening_records_path), Path(assessment_path)]
    payloads = [p.read_bytes() for p in paths]
    summary, screening, assessment = [json.loads(data) for data in payloads]
    rows = screening["original_records"] + screening["additional_records"]
    counts = dict(Counter(r["decision"] for r in rows))
    assert counts == summary["total_counts"], "Screening summary differs from underlying decisions"
    assert len(rows) == summary["total_title_groups"]
    assert len({r["group_id"] for r in rows}) == len(rows)
    retained = {r["group_id"] for r in rows if r["decision"] != "exclude"}
    assessment_rows = assessment["records"]
    assert retained == {r["group_id"] for r in assessment_rows}, "Later linkage does not account for the original retained title groups"
    assert len(retained) == len(assessment_rows) == assessment["initial_retained_groups"]
    resolutions = dict(Counter(r["current_resolution"] for r in assessment_rows))
    assert resolutions == assessment["resolution_counts"]
    progress = {
        "date": summary["date"], "unit": "normalized-title groups",
        "screened": len(rows), "excluded": counts["exclude"], "advanced": counts["advance_fulltext"],
        "uncertain": counts["uncertain"], "retained": len(retained),
        "eligibilityUnresolvedAfterLinkage": resolutions["eligibility_unresolved"],
        "status": summary["stage"], "countsAreNotCatalogueEntries": True,
        "warning": "These counts describe the larger search and assessment workflow. They are normalized-title groups, not the 181 report-family entries displayed in this catalogue and not final included studies. Advanced and uncertain are initial screening decisions; unresolved is a later linkage status. Unresolved does not imply exclusion or that full-text retrieval was attempted.",
        "humanReview": "AI-assisted decisions; human adjudication remains pending.",
        "provenance": {"recordCountsVerified": True, "retainedGroupIdentitiesVerified": True,
            "sources": [{"name": p.name, "sha256": hashlib.sha256(data).hexdigest()} for p, data in zip(paths, payloads)]},
    }
    write_json(REVIEW_PROGRESS, progress)
    print(json.dumps({"screenedTitleGroups": len(rows), "retainedTitleGroups": len(retained), "unresolvedAfterLinkage": resolutions["eligibility_unresolved"]}))


def status_for(row):
    decision = (row.get("originalDecision") or "").lower()
    if row["eligibleRecommendation"]:
        return "eligible-recommendation"
    if decision.startswith("exclude"):
        return "excluded-recommendation"
    if "context" in decision:
        return "contextual"
    if "fulltext" in decision or "full_text" in decision or "pending" in decision:
        return "awaiting-fulltext"
    return "uncertain"


def scope_for(row, status):
    decision = (row.get("originalDecision") or "").lower()
    if status == "eligible-recommendation":
        if "minimal" in decision:
            return "minimal-history"
        if "boundary" in decision:
            return "boundary"
        return "core"
    return {"excluded-recommendation": "not-eligible", "contextual": "contextual"}.get(status, "unresolved")


def browse_tags(row):
    e = row["assessment"]
    # Deliberately excludes numerical outcome/appraisal prose, where comparison
    # models and absence statements are especially liable to create false tags.
    basis = {k: e[k] for k in ("eligibility_reason", "reason", "methods", "mechanism", "person_conditioning", "persona_origin", "person_grounding") if k in e}
    text = " ".join([row["title"], *flatten(basis)]).lower()
    if "evacuat" in text:
        domain = "evacuation"
    elif row["id"].startswith("ROAD") or re.search(r"pedestrian|crossing|driving|driver|automotive|traffic participant|cyclist", text):
        domain = "road-user"
    elif re.search(r"airline|booking|ticketing|transit app|transport.service|service.interface|passenger|travelgyn", text):
        domain = "transport-service"
    elif row["id"].startswith("TRAVEL") or re.search(r"travel|transport|mobility|mode.choice|ridesourc|ride.hail|route.choice|charging|electric.vehicle|battery.electric|\bbev\b|\bev\b|next.location|next.poi|commut|destination", text):
        domain = "travel-activity"
    else:
        domain = "other-unresolved"
    if (row.get("originalDecision") or "").startswith("exclude_nontransport") or row["id"] in NONTRANSPORT_EXCLUSION_IDS:
        domain = "other-unresolved"
    methods = []
    sources = []
    if not (row.get("originalDecision") or "").startswith("exclude"):
        rules = {
            "profile-prompting": r"persona|personae|profile|demographic|trait|role.play|respondent attribute|driver characteristic|\bage/income\b",
            "history-conditioning": r"histor|past behavio|prior (?:action|choice|response|answer)|previous (?:action|choice|response|answer)|recent.trip|traces",
            "retrieval": r"retriev|memory|demonstration|few.shot|(?:^|\W)rag(?:\W|$)",
            "learned-representations": r"embedding|adapter|fine.tun|lora|learned|textgrad|dpo",
            "multi-agent": r"multi.agent|dual.agent|negotiat|household|coordinat|coach|calibrator|profile agents|validation agents",
            "hybrid-prediction": r"downstream|hybrid|lightgbm|classifier|conventional.*predict|propensity|trajectory.predictor",
        }
        source_rules = {
            "authored-profiles": r"authored|constructed.{0,30}(?:persona|profile|driver|trait)|designed.{0,30}(?:persona|profile|driver|trait)|synthetic.{0,30}(?:profile|persona|trait)|archetype|fictional|profile.template|hypothetical",
            "demographic-profiles": r"demograph|\bincome\b|\bgender\b|\bage\b|education|occupation|census|socioeconomic",
            "observed-history": r"observed.*(?:histor|choice|behavior|behaviour)|empirical.*histor|human.*histor|personal.*histor|mobility histor|traces|trip histor",
            "inferred-preferences": r"\binferred\b|infer.{0,20}preference|latent attitude|learned.{0,20}(?:persona|preference)|preference.{0,20}(?:learn|rating)|profile embedding",
            "own-agent-memory": r"\bown\b.{0,30}(?:histor|action|response|answer)|\bagent.s\b.{0,20}(?:past|prior|recent)|minimal.history|syntheticpriorchoices",
            "human-derived-profiles": r"participant|respondent|survey|human.*(?:profile|example|demonstration)|empirical|observed.*attribute",
        }
        methods = [key for key, pattern in rules.items() if re.search(pattern, text)]
        sources = [key for key, pattern in source_rules.items() if re.search(pattern, text)]
        if "minimal" in (row.get("originalDecision") or ""):
            # The assessment's explicit stratum takes precedence over mentions
            # of richer personas or human benchmark data in comparison prose.
            methods = unique([m for m in methods if m != "profile-prompting"] + ["history-conditioning"])
            sources = ["own-agent-memory"]
        if row["id"] == "TRAVEL09":
            # Its eligibility note explicitly contrasts empirical history with
            # the *different* minimal-history stratum; do not tag the contrast.
            sources = [s for s in sources if s != "own-agent-memory"]
    return domain, methods, sources, list(basis)


def model_mentions(e):
    text = " ".join(flatten({k: e[k] for k in ("llm", "methods", "checked_claims_and_corrections", "checked_claims") if k in e}))
    # These are model-family mentions, not a claim that every model was the
    # proposed system. Explicit comparison/version caveats remain in the notes.
    patterns = [("GPT", r"\bGPT[- ]?\d"), ("Llama", r"\bLLaMA[- ]?\d|\bLlama"), ("Gemini", r"Gemini"), ("Claude", r"Claude"), ("Qwen", r"Qwen"), ("DeepSeek", r"DeepSeek"), ("Mistral", r"Mistral"), ("MiniLM", r"MiniLM"), ("BERT", r"\bBERT\b"), ("ERNIE", r"Ernie"), ("Grok", r"Grok")]
    return [label for label, pattern in patterns if re.search(pattern, text, re.I)]


def doi_for(e, urls):
    explicit = e.get("doi")
    for value in [explicit, *urls]:
        if not isinstance(value, str):
            continue
        match = re.search(r"10\.\d{4,9}/[^\s?#<>]+", unquote(value), re.I)
        if match:
            return re.sub(r"\.(?:pdf|html)$", "", match.group(0), flags=re.I).rstrip(".,;)")
    return None


def build_record(row, year_metadata=None):
    e = row["assessment"]
    urls = unique(public_url(v) for v in [row.get("sourceUrl"), e.get("source"), e.get("source_url"), *flatten(e.get("source_urls"))])
    preferred = next((u for u in urls if "openalex.org" not in urlsplit(u).netloc), None)
    source_url = row.get("sourceUrl") or preferred or (urls[0] if urls else None)
    status = status_for(row)
    domain, methods, sources, basis_fields = browse_tags(row)
    locators = unique(flatten(e.get("methods_prompt_figure_locations")) + flatten(e.get("locators")))
    for claim in e.get("checked_claims", []) if isinstance(e.get("checked_claims"), list) else []:
        if isinstance(claim, dict):
            locators += flatten(claim.get("locator"))
    summary = " ".join(flatten(e.get("eligibility_reason") or e.get("reason") or e.get("fulltext_eligibility_basis")))
    notes = unique(flatten({k: e[k] for k in ("methods", "checked_claims_and_corrections", "checked_claims", "checked_outcomes", "corrections", "limitations", "missing_evidence", "scope_of_verification") if k in e}))
    year = e.get("year")
    year = year if isinstance(year, int) and not isinstance(year, bool) and 1900 <= year <= 2100 else None
    reference_year = (year_metadata or {}).get(row["id"])
    year_basis = "Explicitly recorded year" if year else "No explicit matching version year; not inferred from identifiers"
    if year is None and reference_year:
        year = reference_year["year"]
        year_basis = f"Assessed-version bibliography {reference_year['bibkey']}; {reference_year['sourceIdentity']}; human verification pending"
    return {
        "id": row["id"], "title": row["title"], "year": year, "domain": domain,
        "methods": methods, "personaSources": sources, "models": model_mentions(e),
        "status": status, "scope": scope_for(row, status), "summary": summary or "See the recorded assessment; a concise eligibility rationale was not supplied.",
        "evidenceLocations": unique(locators), "sourceUrl": source_url, "sourceUrls": urls,
        "doi": doi_for(e, urls), "version": row.get("version") or e.get("assessed_version") or e.get("version"),
        "appraisal": {"notes": unique(flatten(e.get("appraisal")))},
        "verificationStatus": "human-review-pending", "humanDecision": e.get("human_decision"),
        "originalDecision": row.get("originalDecision"), "eligibleRecommendation": row["eligibleRecommendation"],
        "assessmentNotes": notes, "readStatus": e.get("source_read_status") or e.get("read_depth") or e.get("fulltext_status"),
        "retrievalStatus": e.get("retrieval_status"),
        "classification": {"basis": "Deterministic browse tags inferred from author-created assessment notes; not independently verified paper classifications.", "basisFields": basis_fields, "automated": True, "reviewPending": True, "domainBasis": "Explicit nontransport application in the recorded exclusion rationale" if row["id"] in NONTRANSPORT_EXCLUSION_IDS else "Inferred from the assessment's title and method/rationale fields", "modelMeaning": "Model-family mentions in assessment notes, including comparators and version caveats; not confirmed system identities."},
        "provenance": {"assessmentId": row.get("assessmentId"), "sourceCutoff": SOURCE_CUTOFF, "familyLinkageStatus": row.get("familyLinkageStatus"), "otherAssessmentCount": row.get("otherAssessmentCount", 0), "yearBasis": year_basis, "yearMetadata": reference_year},
    }


def count(records, field):
    return dict(sorted(Counter(r[field] for r in records).items()))


def make_graph(records):
    nodes, edges = {}, []
    lookup = {group: {x["id"]: x for x in TAXONOMY[group]} for group in ("methods", "personaSources")}
    for record in records:
        rid = "report:" + record["id"]
        nodes[rid] = {"id": rid, "label": record["title"], "type": "report", "reportId": record["id"], "status": record["status"], "scope": record["scope"], "domain": record["domain"], "eligibleRecommendation": record["eligibleRecommendation"]}
        for field, kind in (("methods", "method"), ("personaSources", "persona-source")):
            for tag in record[field]:
                tid = kind + ":" + tag
                nodes[tid] = {"id": tid, "label": lookup[field][tag]["label"], "type": kind, "tagId": tag, "inferred": True}
                edges.append({"source": rid, "target": tid, "relation": "tagged_as", "inferred": True, "basis": "Browse classification inferred from assessment notes; not a verified semantic claim."})
        for url in record["sourceUrls"]:
            sid = "source:" + hashlib.sha256(url.encode()).hexdigest()[:16]
            nodes[sid] = {"id": sid, "label": urlsplit(url).netloc, "type": "source", "url": url}
            edges.append({"source": rid, "target": sid, "relation": "documented_source", "inferred": False, "basis": "Public source URL recorded in the assessment ledger; does not imply complete text retrieval."})
    for i, edge in enumerate(edges):
        edge["id"] = f"edge-{i:04d}"
    return {"metadata": {"title": "Evidence catalogue and provenance graph", "isGraphRAG": False, "description": "Report-to-source links reproduce recorded URLs. Method and persona-source links are explicitly inferred browse tags. No relation is a causal claim or evidence of methodological effectiveness.", "sourceCutoff": SOURCE_CUTOFF, "websiteRevision": WEBSITE_REVISION, "nodeCount": len(nodes), "edgeCount": len(edges)}, "nodes": list(nodes.values()), "edges": edges}


def search_records(records, query="", **filters):
    """Reference behavior used for dataset QA; the static UI has its own search."""
    terms = query.casefold().split()
    result = []
    for record in records:
        haystack = " ".join(flatten(record)).casefold()
        if not all(term in haystack for term in terms):
            continue
        if any(value and (value not in record.get(key, []) if isinstance(record.get(key), list) else record.get(key) != value) for key, value in filters.items()):
            continue
        result.append(record)
    return result


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf8", newline="\n")


def build():
    snapshot = json.loads(SNAPSHOT.read_text(encoding="utf8"))
    year_metadata = json.loads(YEAR_METADATA.read_text(encoding="utf8"))["records"] if YEAR_METADATA.exists() else {}
    records = [build_record(row, year_metadata) for row in snapshot["records"]]
    metadata = {
        "title": "Persona-conditioned LLM evidence atlas", "targetJournal": "Communications in Transportation Research", "status": "author-review",
        "sourceCutoff": SOURCE_CUTOFF, "websiteRevision": WEBSITE_REVISION,
        "scope": "Current collection: persona-conditioned generative LLM methods for human transportation behavior. The schema can accommodate later domain extensions; no broader-domain search is claimed.",
        "counts": {"catalogueEntries": len(records), "eligibleRecommendations": sum(r["eligibleRecommendation"] for r in records), "humanVerified": sum(r["humanDecision"] is not None for r in records), "byStatus": count(records, "status"), "byScope": count(records, "scope"), "byDomain": count(records, "domain")},
        "countWarning": "Units are working report-family catalogue entries, not final included studies. Eligible recommendations mix core, boundary and minimal-history evidence. The larger retained search queue is not completely assessed or represented here.",
        "verification": "All public assessment notes are AI-assisted and await human source verification. Current tagging and graph construction add no new full-text assessment.",
        "tagging": "Domain, method and persona-source filters are inferred browse aids; explicit nontransport exclusion grounds take precedence over generic transport keywords. Model filters show family mentions, including comparison models. Years use explicit coded metadata or exact assessed-version bibliography matches; other years remain null.",
        "searchDates": {"OpenAlexFormalExport": "2026-11-10", "TRID": "2026-10-30", "focusedArxiv": "2026-10-30", "broadArxivPartialAttempt": "2026-11-10"},
        "coverage": "Public-source working review. Broad arXiv retrieval and citation follow-up were incomplete at the source cutoff; corpus completeness is not claimed.",
        "reviewProgress": json.loads(REVIEW_PROGRESS.read_text(encoding="utf8")) if REVIEW_PROGRESS.exists() else None,
        "origin": snapshot["metadata"],
    }
    write_json(DATA / "evidence.json", {"metadata": metadata, "taxonomy": TAXONOMY, "records": records})
    graph = make_graph(records)
    write_json(DATA / "graph.json", graph)
    print(json.dumps({"records": len(records), "eligibleRecommendations": metadata["counts"]["eligibleRecommendations"], "graphNodes": len(graph["nodes"]), "graphEdges": len(graph["edges"])}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--import-source", type=Path, help="Import and sanitize an author-created evidence_catalog.json; never supply a full-text/abstract export.")
    parser.add_argument("--import-bibliography", type=Path, help="Existing assessed-version references.bib, used only with --import-reference-provenance.")
    parser.add_argument("--import-reference-provenance", type=Path, help="Existing added_reference_provenance.json, used only with --import-bibliography.")
    parser.add_argument("--import-screening-summary", type=Path, help="Existing screening_progress.json; requires screening records and assessment progress.")
    parser.add_argument("--import-screening-records", type=Path, help="Existing consolidated_current_decisions.json; only verified counts and hashes are published.")
    parser.add_argument("--import-assessment-progress", type=Path, help="Existing assessment_progress.json; only verified counts and hashes are published.")
    arguments = parser.parse_args()
    if arguments.import_source:
        import_source(arguments.import_source)
    if arguments.import_bibliography or arguments.import_reference_provenance:
        if not (arguments.import_bibliography and arguments.import_reference_provenance):
            parser.error("Both bibliography and reference provenance paths are required for year enrichment.")
        import_year_metadata(arguments.import_bibliography, arguments.import_reference_provenance)
    progress_inputs = [arguments.import_screening_summary, arguments.import_screening_records, arguments.import_assessment_progress]
    if any(progress_inputs):
        if not all(progress_inputs):
            parser.error("All three screening-summary, screening-records, and assessment-progress paths are required.")
        import_review_progress(*progress_inputs)
    build()
