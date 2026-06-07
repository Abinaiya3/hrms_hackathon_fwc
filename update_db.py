from sqlalchemy import text
from database import engine

def run_migrations():
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
        try:
            conn.execute(text("ALTER TABLE employees ADD COLUMN candidate_id INTEGER REFERENCES users(id);"))
            print("Added candidate_id to employees")
        except Exception as e:
            print("candidate_id might already exist:", e)
            
        try:
            conn.execute(text("ALTER TABLE employees ADD COLUMN initial_password VARCHAR;"))
            print("Added initial_password to employees")
        except Exception as e:
            print("initial_password might already exist:", e)

if __name__ == "__main__":
    run_migrations()
