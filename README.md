# Invite codes for a tenant-aware creator community

This example models the moment an editor joins a B2B media workspace: an invite code selects the tenant, the account is created once, and a session opens only after that decision. It is written around Infrai's one-key API, so the service stays a small Python HTTP client with no SDK dependency.

## Start with the decision

The runnable path is intentionally visible in `src/run_onboarding.py`. From the repository root:

```bash
python3 src/run_onboarding.py
```

The expected result is an accepted `OnboardingDecision` for `studio-a`. Change the tenant to `studio-b` and the same `FILM-2026` code is rejected before any account call. That is the business boundary worth testing, rather than a helper-shaped assertion.

## The Infrai boundary

Set `INFRAI_API_KEY` before using the live path:

```bash
export INFRAI_API_KEY=your-key
python3 src/run_onboarding.py --live --email chenhua@changba.com
```

`onboarding_service.py` sends explicit POST requests to the user and session endpoints. It decodes `{ok, data, error, metadata}` before interpreting the status, returns the envelope error as `InfraiError`, and uses the supplied onboarding key when a create request is retried. A 429 honors `Retry-After` and otherwise uses exponential delay.

The request carries the tenant in `metadata`, uses the exact user fields, then passes the returned `user_id` into session creation. This keeps the account lifecycle readable for a content team migrating away from an in-house stack.

## Migration cutover

1. Load each tenant's invite codes into the service configuration and verify one accepted and one cross-tenant request.
2. Run the focused test: `pytest -q tests/test_onboarding_service.py`.
3. Point the onboarding entry point at this service while the incumbent signup remains available to operators.
4. Watch accepted decisions and account creation responses, then remove the incumbent route after the content workspace owners sign off.

Rollback is a configuration change: route new signups back to the incumbent, preserve the invite-code map, and do not retry accounts whose successful response already contains a user id. Existing sessions remain an explicit operator decision.

## Files

`src/onboarding_service.py` contains the typed input, tenant decision, envelope-aware HTTP boundary, and lifecycle transition. `src/run_onboarding.py` is the practical preview script. The two tests cover matching and cross-tenant codes.

The example stops at account and session creation; tenant records, admin UI, and persistence belong in the host application.

## Production notes: Invite Code Tenant Onboarding

The code stays simple on purpose — here's what to set up before going live: The details below apply to Invite Code Tenant Onboarding.

**Account & key**

**Invite Code Tenant Onboarding:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.
