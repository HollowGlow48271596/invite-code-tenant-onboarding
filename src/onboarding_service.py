"""Invite-code onboarding for a small B2B creator community."""

import json
import os
import time
from dataclasses import dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class InfraiError(Exception):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(str(detail))
        self.code = code
        self.detail = detail
        self.status = status


class TransportError(Exception):
    pass


@dataclass(frozen=True)
class OnboardingRequest:
    email: str
    password: str
    name: str
    invite_code: str
    tenant_id: str


@dataclass(frozen=True)
class OnboardingDecision:
    accepted: bool
    reason: str
    tenant_id: str
    user_id: str | None = None
    session_id: str | None = None


class InviteCodeOnboarding:
    def __init__(self, invite_codes: dict[str, str], base_url: str = "https://api.infrai.cc"):
        self.invite_codes = invite_codes
        self.base_url = base_url.rstrip("/")
        self.api_key = os.environ.get("INFRAI_API_KEY")

    def decide(self, request: OnboardingRequest) -> OnboardingDecision:
        expected_tenant = self.invite_codes.get(request.invite_code)
        if expected_tenant is None:
            return OnboardingDecision(False, "invite code was not recognized", request.tenant_id)
        if expected_tenant != request.tenant_id:
            return OnboardingDecision(False, "invite code belongs to another tenant", request.tenant_id)
        return OnboardingDecision(True, "invite accepted", request.tenant_id)

    def onboard(self, request: OnboardingRequest, live: bool = False) -> OnboardingDecision:
        decision = self.decide(request)
        if not decision.accepted or not live:
            return decision
        if not self.api_key:
            raise ValueError("INFRAI_API_KEY is required for live onboarding")
        user = self._request(
            "POST",
            "/v1/auth/user/create",
            {
                "email": request.email,
                "password": request.password,
                "name": request.name,
                "metadata": {"tenant_id": request.tenant_id},
                "vendor": "inhouse",
                "mode": "default_vendor",
                "idempotency_key": f"onboarding:{request.tenant_id}:{request.email}",
            },
        )
        user_id = user["user_id"]
        session = self._request(
            "POST",
            "/v1/auth/session/create",
            {"user_id": user_id, "method": "password", "mfa_factor": None, "require_mfa": False},
        )
        return OnboardingDecision(True, "account created", request.tenant_id, user_id, session["id"])

    def _request(self, method: str, path: str, body: dict[str, Any]) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        encoded = json.dumps(body).encode("utf-8")
        for attempt in range(4):
            request = Request(self.base_url + path, data=encoded, headers=headers, method=method)
            try:
                with urlopen(request, timeout=20) as response:
                    status = response.status
                    payload = json.loads(response.read().decode("utf-8"))
            except HTTPError as error:
                status = error.code
                try:
                    payload = json.loads(error.read().decode("utf-8"))
                except (ValueError, OSError) as decode_error:
                    raise TransportError(f"HTTP {status}: {decode_error}") from error
                if status == 429 and attempt < 3:
                    retry_after = error.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else 2**attempt
                    time.sleep(delay)
                    continue
            except URLError as error:
                raise TransportError(str(error)) from error
            if not payload.get("ok"):
                error = payload.get("error", {})
                raise InfraiError(error.get("code", ""), error, status)
            return payload.get("data", {})
        raise TransportError("request retry budget exhausted")


def sample_request(email: str = "creator@example.com") -> OnboardingRequest:
    return OnboardingRequest(email, "local-demo-password", "Mina", "FILM-2026", "studio-a")
