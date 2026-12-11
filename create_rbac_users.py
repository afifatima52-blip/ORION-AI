
from backend.app.database.connection import SessionLocal
from backend.app.models.user import User
from backend.app.core.security import hash_password


def create_rbac_users():

    db = SessionLocal()

    test_users = [
        {
            "username": "orion_analyst",
            "email": "orion_analyst@example.com",
            "password": "AnalystDemo2026!",
            "role": "analyst"
        },
        {
            "username": "orion_admin",
            "email": "orion_admin@example.com",
            "password": "AdminDemo2026!",
            "role": "admin"
        }
    ]

    try:
        for user_data in test_users:

            existing_user = db.query(User).filter(
                (User.username == user_data["username"]) |
                (User.email == user_data["email"])
            ).first()

            if existing_user:
                print(
                    f"Already exists: {user_data['username']} "
                    f"(role: {existing_user.role})"
                )
                continue

            new_user = User(
                username=user_data["username"],
                email=user_data["email"],
                hashed_password=hash_password(user_data["password"]),
                role=user_data["role"],
                is_active=True
            )

            db.add(new_user)
            print(f"Prepared: {user_data['username']}")

        db.commit()
        print("\nRBAC test users setup completed!")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    create_rbac_users()
