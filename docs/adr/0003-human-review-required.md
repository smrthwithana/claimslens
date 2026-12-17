# ADR-0003: Human review is mandatory for consequential assessments

- Status: Accepted
- Date: 2026-12-16

## Decision

AI may analyse, classify, identify inconsistencies, and recommend actions. It may not autonomously approve or reject a claim. A qualified human reviewer must record the consequential decision.

## Rationale

LLM outputs are probabilistic and may be incomplete or incorrect. Human review limits harm and preserves accountability.

## Consequence

Assessment APIs expose recommendations and uncertainty, while review APIs accept only authenticated human decisions and record rationale and audit history.
