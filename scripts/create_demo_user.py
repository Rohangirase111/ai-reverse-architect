"""Create the shared demo account listed in the README. Safe to run more than once."""
import sys
from pathlib import Path

# Lets this script import the backend package when run from the project root.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.services.auth_service import authenticate_user, register_user  # noqa: E402

DEMO_EMAIL = "demo@reversearchitect.local"
DEMO_PASSWORD = "demo-password-123"
DEMO_NAME = "Demo Student"


def main() -> None:
    if authenticate_user(DEMO_EMAIL, DEMO_PASSWORD) is not None:
        print("Demo account already exists and the password works.")
        return
    try:
        user_id = register_user(DEMO_EMAIL, DEMO_NAME, DEMO_PASSWORD)
    except ValueError as exc:
        print(f"Could not create demo account: {exc}")
        raise SystemExit(1)
    print(f"Demo account created with id {user_id}.")


if __name__ == "__main__":
    main()