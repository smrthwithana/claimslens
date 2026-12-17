# ADR-0006: Security and dependency review is a build gate

- Status: Accepted
- Date: 2026-12-16

## Decision

Every build must include a security and dependency review before acceptance. The review includes dependency-tree validation, lockfile reproducibility, vulnerability scanning, and documented remediation or explicitly approved exceptions.

## Rationale

A working build with known critical vulnerabilities is not production-minded or complete under the Engineering Constitution.

## Consequence

Build acceptance checklists must include the commands, results, affected dependency paths, practical impact, mitigation, and any remaining limitation. Vulnerabilities may not be hidden with audit suppression or force-upgraded into an unverified state.
