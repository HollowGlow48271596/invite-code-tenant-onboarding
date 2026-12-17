import argparse

from onboarding_service import InviteCodeOnboarding, sample_request


def main() -> None:
    parser = argparse.ArgumentParser(description="Preview invite-code onboarding")
    parser.add_argument("--live", action="store_true", help="create the account through Infrai")
    parser.add_argument("--email", help="recipient email required for live onboarding")
    args = parser.parse_args()
    if args.live and not args.email:
        parser.error("--email is required with --live")
    service = InviteCodeOnboarding({"FILM-2026": "studio-a"})
    decision = service.onboard(sample_request(args.email) if args.email else sample_request(), live=args.live)
    print(decision)


if __name__ == "__main__":
    main()
