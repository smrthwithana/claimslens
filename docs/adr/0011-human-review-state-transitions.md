# ADR-0011: Human review decisions and explicit claim state transitions

## Status

Accepted for Build 6

## Decision

Only an authenticated Admin or Claims Reviewer may record a review decision. The allowed human decisions are `approve_claim`, `reject_claim`, and `request_more_evidence`. Each decision requires a rationale and is persisted in an append-oriented `review_decisions` table with reviewer identity, assessment, decision, rationale, and an idempotency key.

Recording `approve_claim` or `reject_claim` changes the claim lifecycle state to the corresponding human decision. `request_more_evidence` changes it to `needs_more_evidence`. The transition is performed in one transaction with the review record and audit event, using a row lock and claim version increment to prevent lost updates. The AI assessment itself remains advisory and never performs this transition.

Reviewers can access only claims permitted by the existing server-side ownership/role policy. Admins can access all claims. The reviewer queue exposes completed, unreviewed assessments within that scope.

## Consequences

- Human accountability is explicit and queryable.
- Replayed review requests cannot create duplicate decisions.
- Concurrent reviewers receive a safe conflict instead of silently overwriting a decision.
- The initial reviewer dashboard remains small and local-first; assignment workflows and multi-reviewer quorum policies are deferred.
