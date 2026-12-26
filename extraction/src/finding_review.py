"""Apply the reviewed decisions only to the exact extraction that was examined."""
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from src.config import ANALYSIS_DIR, METADATA_DIR, TEXT_DIR, format_apa_citation


def reconcile_reference(article):
    doi = article["doi"]
    slug = doi.replace("/", "_")
    raw = METADATA_DIR / "articles_raw_sources" / (slug + ".json")
    sources = json.loads(raw.read_text(encoding="utf8")) if raw.exists() else {}
    crossref = sources.get("crossref") or {}
    pubmed = sources.get("pubmed") or {}
    if doi.startswith("10.21203/"):
        for field in ("title", "year", "authors"):
            if crossref.get(field):
                article[field] = crossref[field]
        article.update(journal="Research Square [preprint]", volume="", issue="", pages="",
                       pmid="", pmcid="", pubmed_url="", pmc_url="", europepmc_url="")
    elif doi.startswith("10.34785/bums024."):
        article["journal"] = "Journal of Birjand University of Medical Sciences"
    elif pubmed.get("authors") and str(pubmed.get("pmid")) == str(article.get("pmid")):
        article["authors"] = pubmed["authors"]
    authors = [" ".join(name.replace("MitraMoodi", "Mitra Moodi").replace("Mohammadparast_Tabas", "Mohammadparast Tabas").split()) for name in article["authors"]]
    if authors:
        article.update(authors=authors, first_author=authors[0])
    start, _, end = str(article.get("pages") or "").partition("-")
    if start == end:
        article["pages"] = start
    article["apa_citation"] = format_apa_citation(article)
    text = TEXT_DIR / (slug + ".txt")
    if text.exists():
        with text.open(encoding="utf8") as f:
            match = re.search(r"10\.21203/rs\.3\.rs-\d+/v\d+", f.read(4200))
        if match:
            article["cached_preprint"] = match.group()


def review_findings(rows, articles):
    ledger = json.loads((Path(__file__).parents[1] / "finding_review.json").read_text(encoding="utf8"))
    candidates = [r for r in rows if not r["is_duplicate_study"]]
    fields = ("finding_id", "doi", "metric_type", "value", "ci_95", "p_value", "origin", "section", "evidence_quote")
    snapshot = [[r[k] for k in fields] for r in candidates]
    if hashlib.sha256(json.dumps(snapshot).encode()).hexdigest() != ledger["snapshot"]:
        raise ValueError("Extraction changed. Reconcile finding IDs with the reviewed sources before publishing.")
    decisions = ledger["decisions"]
    if set(decisions) != {r["finding_id"] for r in candidates}:
        raise ValueError("Incomplete finding review")
    results = []
    audit = []
    allowed = {"metric_type", "value", "numeric_value", "ci_95", "ci_low", "ci_high",
               "p_value", "origin", "section", "evidence_quote", "source_level"}
    for row in candidates:
        fid = row["finding_id"]
        decision = decisions[fid]
        status, basis = decision["status"], decision["basis"]
        changes = decision["changes"]
        if status not in {"keep", "correct", "exclude"} or not decision["note"] or changes.keys() - allowed:
            raise ValueError(f"Invalid decision for {fid}")
        final = {}
        if status != "exclude":
            if basis not in {"abstract", "fulltext"}:
                raise ValueError(f"Missing source for {fid}")
            final = {**row, **changes, "review_note": decision["note"], "review_status": status,
                     "source_level": "FULL_TEXT" if basis == "fulltext" else "ABSTRACT"}
            results.append(final)
        columns = ("metric_type", "value", "ci_95", "p_value", "origin", "section", "source_level")
        audit.append([fid, row["article_id"], row["doi_url"], status, basis, decision["note"],
                      *[row[k] for k in columns], *[final.get(k, "") for k in columns]])
    with (ANALYSIS_DIR / "finding_review.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        labels = ("Metric", "Value", "CI", "P", "Origin", "Section", "Source level")
        writer.writerow(["Finding ID", "Article", "Source", "Decision", "Checked against", "Source locator and decision",
                         *["Original " + k for k in labels], *["Retained " + k for k in labels]])
        writer.writerows(audit)
    counts = Counter(r["article_id"] for r in results)
    for article in articles:
        article["quant_findings_count"] = counts[article["article_id"]]
    return results, Counter(d["status"] for d in decisions.values())
