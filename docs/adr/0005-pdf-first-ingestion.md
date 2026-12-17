# ADR-0005: PDF-first document ingestion

- Status: Accepted
- Date: 2026-12-16

## Decision

The first document-ingestion build supports PDF only. The ingestion boundary uses an adapter so additional formats can be added without changing claim-analysis contracts.

## Rationale

PDF is the initial product requirement, and limiting formats keeps validation, extraction, and security testing tractable.

## Consequence

Unsupported formats fail explicitly. No fake success or silent conversion is permitted.
