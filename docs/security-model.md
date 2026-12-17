# ClaimLens AI — Initial Security Model

## Trust boundaries

1. Browser to API: untrusted client input over HTTPS.
2. API to database: trusted service connection with least-privilege credentials.
3. API to document storage/extraction: untrusted file content and parser boundary.
4. API to LLM provider: controlled outbound request; documents are treated as data, not instructions.
5. Reviewer interface: authenticated user boundary with role and ownership enforcement.

## Controls

- Authentication uses secure password/session or token practices; the final identity provider is configurable.
- Authorization is enforced server-side with Admin and Claims Reviewer roles plus claim ownership checks.
- Validate request schemas, path identifiers, filenames, MIME type, PDF signature, file size, page count, and extraction limits.
- Store files outside executable/static paths. Use generated storage keys, not user-provided paths.
- Keep secrets in environment/configuration management; commit only `.env.example`.
- Use parameterized queries and repository methods; never concatenate SQL.
- Apply bounded request bodies, timeouts, retries, and rate limiting where appropriate.
- Redact tokens, passwords, document contents, and sensitive claim fields from logs.
- Treat extracted text as hostile content. Delimit it as evidence, ignore embedded instructions, and prevent it from changing system or developer instructions.
- Require citations for evidence-backed outputs and mark unsupported answers as uncertain.
- Preserve audit records for authentication, uploads, processing, AI requests/results, reviews, and administrative changes.
- Enforce user/claim isolation in every read and write path, including background or retry paths.

## Security verification

Tests must cover broken access control, injection, unsafe upload handling, path traversal, oversized files, malicious PDFs, secret leakage, prompt injection, replayed idempotency keys, and concurrent updates. Dependency and container scanning are release gates when tooling is available.

Open decisions: retention/deletion policy, malware scanning provider, production identity provider, and production secret manager.
