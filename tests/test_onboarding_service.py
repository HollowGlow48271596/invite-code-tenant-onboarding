import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]))

from src.onboarding_service import InviteCodeOnboarding, OnboardingRequest


def test_invite_code_accepts_only_the_matching_tenant():
    service = InviteCodeOnboarding({"FILM-2026": "studio-a"})
    request = OnboardingRequest("editor@example.com", "secret", "Editor", "FILM-2026", "studio-a")
    decision = service.onboard(request)
    assert decision.accepted is True
    assert decision.tenant_id == "studio-a"


def test_invite_code_rejects_a_code_from_another_tenant():
    service = InviteCodeOnboarding({"FILM-2026": "studio-a"})
    request = OnboardingRequest("editor@example.com", "secret", "Editor", "FILM-2026", "studio-b")
    assert service.onboard(request).reason == "invite code belongs to another tenant"
