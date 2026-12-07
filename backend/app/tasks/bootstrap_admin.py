from app.db.session import SessionLocal
from app.services.admin_user_service import bootstrap_admin


def main() -> int:
    with SessionLocal() as db:
        user = bootstrap_admin(db)
    print(f"Administrator enabled for {user.email}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
