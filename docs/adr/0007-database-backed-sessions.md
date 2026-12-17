# ADR-0007: Use database-backed opaque sessions for initial authentication

- Status: Accepted
- Date: 2026-12-17

## Decision

Initial local authentication uses a random opaque session token delivered in an HttpOnly cookie. Only a hash of the token is stored in PostgreSQL, with expiry, revocation, and user foreign keys.

## Rationale

Database-backed sessions support explicit logout and revocation without adding Redis or another service. Opaque tokens avoid exposing authorization claims to the browser and keep the initial implementation simple and provider-independent.

## Consequences

Session lookup is a database read on authenticated requests. Cookie security attributes, expiry, and same-site policy are centralized configuration. A future external identity provider can map identities to the same user and role model.
