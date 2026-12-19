# ADR-0010: Provider-neutral claim analysis with evidence-only outputs

## Status

Accepted for Build 5 local development

## Decision

Claim analysis depends on an `AnalysisProvider` protocol. Build 5 ships a deterministic local rule-based provider that consumes bounded retrieved chunks and produces structured risk signals, inconsistency findings, recommendations, uncertainty, and evidence references. The provider identifier and prompt/ruleset version are persisted with every assessment.

The analysis result is explicitly advisory. It cannot approve, reject, close, or otherwise change a claim outcome. Every finding must reference one or more retrieved source chunks, or the result must state that evidence is insufficient. Assessment creation is idempotent per authenticated actor and request key, and all consequential assessment events are audited.

## Context

The approved architecture requires replaceable AI providers and prohibits autonomous consequential decisions. A deterministic baseline gives the project a testable analysis contract and safety behavior before an external LLM provider is introduced. Future providers must implement the same structured output contract and preserve source citations.

## Consequences

- Local development has no model credentials, network dependency, or hidden LLM behavior.
- The baseline detects only configured lexical/rule patterns and is not a production risk model.
- Provider changes do not require changes to the API or persistence contract.
- Human review remains mandatory for consequential assessments; Build 6 owns review decisions.
