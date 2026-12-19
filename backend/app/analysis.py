import re
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class AnalysisEvidence:
    document_id: str
    document_version_id: str
    page_number: int
    chunk_ordinal: int
    similarity_score: float
    text: str
    embedding_model_id: str

    def citation(self) -> dict:
        return {
            "documentId": self.document_id,
            "documentVersionId": self.document_version_id,
            "pageNumber": self.page_number,
            "chunkOrdinal": self.chunk_ordinal,
            "similarityScore": round(self.similarity_score, 6),
            "snippet": self.text[:500],
            "embeddingModelId": self.embedding_model_id,
        }


class AnalysisProvider(Protocol):
    provider_id: str
    prompt_version: str

    def analyze(self, focus: str, evidence: list[AnalysisEvidence]) -> dict: ...


class LocalRulesAnalysisProvider:
    provider_id = "local-rules-v1"
    prompt_version = "ruleset-1"

    def analyze(self, focus: str, evidence: list[AnalysisEvidence]) -> dict:
        if not evidence:
            return {"summary": "Insufficient evidence was retrieved for this assessment.", "insufficientEvidence": True, "findings": [], "uncertainty": 1.0}
        findings: list[dict] = []
        risk_patterns = [
            ("fraud", "high", "Potential fraud-related language", "A retrieved document contains fraud-related language.", "Reviewer should verify the underlying facts and source document."),
            ("inconsistent", "medium", "Explicit inconsistency signal", "A retrieved document explicitly describes information as inconsistent.", "Reviewer should reconcile the referenced statements."),
            ("excluded", "medium", "Exclusion language detected", "A retrieved document contains exclusion language that may affect coverage interpretation.", "Reviewer should verify the applicable policy wording."),
            ("late", "low", "Timing concern detected", "A retrieved document contains late or delayed timing language.", "Reviewer should verify dates against the claim timeline."),
        ]
        for token, severity, title, explanation, recommendation in risk_patterns:
            matches = [item for item in evidence if token in item.text.lower()]
            if matches:
                findings.append({"category": "risk", "severity": severity, "title": title, "explanation": explanation, "recommendation": recommendation, "citations": [matches[0].citation()]})

        contradiction_pairs = (("covered", "not covered", "Coverage wording conflict"), ("approved", "denied", "Outcome wording conflict"))
        for positive, negative, title in contradiction_pairs:
            positive_items = [item for item in evidence if positive in item.text.lower() and negative not in item.text.lower()]
            negative_items = [item for item in evidence if negative in item.text.lower()]
            if positive_items and negative_items:
                findings.append({"category": "inconsistency", "severity": "high", "title": title, "explanation": f"Retrieved evidence contains both '{positive}' and '{negative}' wording.", "recommendation": "Reviewer should compare the source documents and resolve the discrepancy before deciding the claim.", "citations": [positive_items[0].citation(), negative_items[0].citation()]})

        amount_pattern = re.compile(r"(?:amount|total|deductible)[^0-9]{0,20}(\d+(?:[.,]\d{2})?)", re.IGNORECASE)
        amounts: list[tuple[str, AnalysisEvidence]] = []
        for item in evidence:
            match = amount_pattern.search(item.text)
            if match:
                amounts.append((match.group(1).replace(",", ""), item))
        if len({value for value, _ in amounts}) > 1:
            findings.append({"category": "inconsistency", "severity": "medium", "title": "Conflicting monetary values", "explanation": "Retrieved evidence contains different amount, total, or deductible values.", "recommendation": "Reviewer should verify the authoritative monetary value and supporting source.", "citations": [item.citation() for _, item in amounts[:2]]})

        uncertainty = 0.2 if findings else 0.65
        summary = f"Found {len(findings)} advisory finding(s) from {len(evidence)} retrieved evidence chunk(s)." if findings else "No configured risk or inconsistency pattern was found in the retrieved evidence."
        return {"summary": summary, "insufficientEvidence": False, "findings": findings, "uncertainty": uncertainty}
