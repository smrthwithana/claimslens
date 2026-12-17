# ADR-0002: Provider-independent AI gateway

- Status: Accepted
- Date: 2026-12-16

## Decision

Application code depends on internal interfaces for completion, structured output, embeddings, and usage metadata. Provider adapters implement those interfaces. Model and prompt versions are stored with every assessment.

## Rationale

This prevents vendor lock-in and makes provider changes testable without rewriting claim or retrieval logic.

## Consequence

Provider-specific features may be used only behind an adapter and must have a fallback or an explicitly documented capability requirement.
