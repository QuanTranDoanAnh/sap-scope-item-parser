from pathlib import Path
import sys

# Add project root to Python path
PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from repositories.user_repository import UserRepository  # noqa: E402


if __name__ == "__main__":
    repo = UserRepository()

    username = "admin"

    existing_user = repo.get_user_by_username(username)

    if existing_user:
        print(f"Admin user already exists: {username}")
    else:
        user_id = repo.create_user(
            username=username,
            password="ChangeMe123!",
            email="admin@example.com",
            display_name="System Administrator",
            global_role="ADMIN",
            status="ACTIVE",
            created_by="system",
            must_change_password=True,
        )

        print(f"Created admin user: {user_id}")
        print("Username: admin")
        print("Password: ChangeMe123!")
