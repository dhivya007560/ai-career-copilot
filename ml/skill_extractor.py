"""NLP-based skill extraction and normalization using spaCy + taxonomy dictionary."""

from dataclasses import dataclass
import csv
from functools import lru_cache
from pathlib import Path
import re
from typing import Any, Dict, List, Set

import spacy
from spacy.matcher import PhraseMatcher

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SKILLS_CSV_PATH = PROJECT_ROOT / "datasets" / "skills.csv"

SKILL_CATEGORIES = [
    "Programming Languages",
    "Data Science",
    "Machine Learning",
    "Deep Learning",
    "Web Development",
    "Database",
    "Cloud Computing",
    "Soft Skills",
]

# Short/ambiguous tokens requiring exact case-sensitive or stricter matching
_CASE_SENSITIVE_ALIASES = {"R", "Go"}


@dataclass(frozen=True)
class SkillEntry:
    name: str
    normalized_name: str
    category: str
    synonyms: tuple[str, ...]
    description: str


@lru_cache(maxsize=1)
def load_skill_taxonomy(csv_path: str | None = None) -> List[SkillEntry]:
    """Load canonical skills and synonyms from datasets/skills.csv."""
    path = Path(csv_path) if csv_path else SKILLS_CSV_PATH
    entries: List[SkillEntry] = []
    with path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            raw_syns = [s.strip() for s in (row.get("synonyms") or "").split("|") if s.strip()]
            entries.append(
                SkillEntry(
                    name=row["name"].strip(),
                    normalized_name=row["normalized_name"].strip(),
                    category=row["category"].strip(),
                    synonyms=tuple(raw_syns),
                    description=(row.get("description") or "").strip(),
                )
            )
    return entries


@lru_cache(maxsize=1)
def _load_spacy_nlp():
    try:
        return spacy.load("en_core_web_sm", disable=["ner", "parser"])
    except OSError:
        return spacy.blank("en")


@lru_cache(maxsize=1)
def _build_matchers():
    nlp = _load_spacy_nlp()
    entries = load_skill_taxonomy()

    lower_matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
    alias_to_entry: Dict[str, SkillEntry] = {}
    regex_rules: List[tuple[re.Pattern[str], SkillEntry]] = []

    for entry in entries:
        all_forms = [entry.name, *entry.synonyms]
        phrase_patterns = []
        for form in all_forms:
            cleaned = form.strip()
            if not cleaned:
                continue
            if cleaned in _CASE_SENSITIVE_ALIASES:
                pattern = re.compile(rf"(?<![A-Za-z0-9_]){re.escape(cleaned)}(?![A-Za-z0-9_])")
                regex_rules.append((pattern, entry))
                continue
            if any(ch in cleaned for ch in "+#./"):
                pattern = re.compile(
                    rf"(?<![A-Za-z0-9_]){re.escape(cleaned)}(?![A-Za-z0-9_])",
                    flags=re.IGNORECASE,
                )
                regex_rules.append((pattern, entry))
            alias_to_entry[cleaned.lower()] = entry
            phrase_patterns.append(nlp.make_doc(cleaned))

        if phrase_patterns:
            lower_matcher.add(entry.normalized_name, phrase_patterns)

    return nlp, lower_matcher, alias_to_entry, regex_rules


def normalize_skill_name(raw_skill: str) -> str | None:
    """Map an arbitrary skill alias/abbreviation to its canonical skill name."""
    candidate = raw_skill.strip()
    if not candidate:
        return None
    _, _, alias_to_entry, _ = _build_matchers()
    if candidate in _CASE_SENSITIVE_ALIASES:
        return candidate
    entry = alias_to_entry.get(candidate.lower())
    if entry:
        return entry.name
    for e in load_skill_taxonomy():
        if e.normalized_name == candidate.lower():
            return e.name
        if candidate.lower() in [s.lower() for s in e.synonyms]:
            return e.name
    return None


def extract_skills(text: str) -> Dict[str, Any]:
    """Extract, normalize, and categorize technical and soft skills from text."""
    if not text or not text.strip():
        return {
            "skills": [],
            "by_category": {cat: [] for cat in SKILL_CATEGORIES},
            "technical_skills": [],
            "soft_skills": [],
            "total_detected": 0,
        }

    nlp, lower_matcher, _, regex_rules = _build_matchers()
    entries_by_norm = {e.normalized_name: e for e in load_skill_taxonomy()}

    doc = nlp(text)
    matched_norms: Dict[str, float] = {}

    # 1. spaCy PhraseMatcher (token-aligned, case-insensitive)
    for match_id, _start, _end in lower_matcher(doc):
        norm_key = nlp.vocab.strings[match_id]
        matched_norms[norm_key] = max(matched_norms.get(norm_key, 0.0), 0.95)

    # 2. Boundary-safe regex matcher for symbolic & case-sensitive skills (C++, C#, R, Go, Node.js, CI/CD)
    for pattern, entry in regex_rules:
        if pattern.search(text):
            matched_norms[entry.normalized_name] = max(
                matched_norms.get(entry.normalized_name, 0.0), 0.98
            )

    # 3. Lemmatized token check for multi-word/inflected soft & analytical phrases
    lemmas_text = " ".join(token.lemma_.lower() for token in doc if not token.is_space)
    if lemmas_text and lemmas_text != text.lower():
        lemma_doc = nlp(lemmas_text)
        for match_id, _start, _end in lower_matcher(lemma_doc):
            norm_key = nlp.vocab.strings[match_id]
            matched_norms[norm_key] = max(matched_norms.get(norm_key, 0.0), 0.90)

    by_category: Dict[str, List[str]] = {cat: [] for cat in SKILL_CATEGORIES}
    skills_list: List[Dict[str, Any]] = []
    technical_skills: List[str] = []
    soft_skills: List[str] = []

    for norm_key in sorted(matched_norms.keys()):
        entry = entries_by_norm.get(norm_key)
        if not entry:
            continue
        skills_list.append(
            {
                "name": entry.name,
                "normalized_name": entry.normalized_name,
                "category": entry.category,
                "confidence": matched_norms[norm_key],
            }
        )
        by_category.setdefault(entry.category, []).append(entry.name)
        if entry.category == "Soft Skills":
            soft_skills.append(entry.name)
        else:
            technical_skills.append(entry.name)

    return {
        "skills": skills_list,
        "by_category": by_category,
        "technical_skills": sorted(technical_skills),
        "soft_skills": sorted(soft_skills),
        "total_detected": len(skills_list),
    }


def extract_skill_names(text: str) -> Set[str]:
    """Convenience helper returning canonical skill names extracted from text."""
    return {item["name"] for item in extract_skills(text)["skills"]}
