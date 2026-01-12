from app.database import create_db_and_tables, engine
from app.models import Employee, EmployeeStatus
from sqlmodel import Session

def seed_data():
    create_db_and_tables()
    with Session(engine) as session:
        # Check if users exist
        if session.query(Employee).first():
            print("Database already seeded.")
            return

        users = [
            Employee(username="admin", password="password123", full_name="Administrator", role="admin", current_status=EmployeeStatus.IN_OFFICE),
            Employee(username="hendra", password="password123", full_name="Hendra", role="staff", current_status=EmployeeStatus.ABSENT),
            Employee(username="budi", password="password123", full_name="Budi Santoso", role="staff", current_status=EmployeeStatus.OUT_OF_TOWN, last_activity="Dinas ke Jakarta"),
            Employee(username="siti", password="password123", full_name="Siti Aminah", role="staff", current_status=EmployeeStatus.IN_TOWN_DUTY, last_activity="Rapat di Pemda"),
        ]
        
        for user in users:
            session.add(user)
        
        session.commit()
        print("Database seeded successfully with test users.")

if __name__ == "__main__":
    seed_data()
