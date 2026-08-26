"""Initialize database tables and seed reference data."""

from app.core.security import hash_password
from app.db.session import Base, SessionLocal, engine
from app.models import (
    Authorization,
    AuthorizationDocument,
    AuthorizationEvidence,
    AuthorizationStatus,
    DiagnosticOrder,
    DiagnosticTest,
    Insurer,
    InsurerStaff,
    InsurancePolicy,
    Laboratory,
    LaboratoryStaff,
    Notification,
    NotificationType,
    OrderStatus,
    Patient,
    PolicySection,
    Priority,
    Provider,
    Report,
    ReportStatus,
    Role,
    RoleName,
    TestStatus,
    User,
    Visit,
    VisitStatus,
)
from datetime import date, datetime, timedelta, timezone


ROLE_DEFINITIONS = [
    (RoleName.PATIENT, "Patient portal access"),
    (RoleName.PROVIDER, "Healthcare provider coordination"),
    (RoleName.LAB, "Laboratory diagnostics workflow"),
    (RoleName.INSURER, "Prior authorization review"),
    (RoleName.ADMIN, "Platform administration"),
]


def init_db() -> None:
    try:
        Base.metadata.create_all(bind=engine)
    except Exception as exc:
        raise RuntimeError(
            "Could not connect to PostgreSQL. Start it with `docker compose up -d db` "
            "and confirm DATABASE_URL in .env."
        ) from exc
    db = SessionLocal()
    try:
        if db.query(Role).count() == 0:
            for name, description in ROLE_DEFINITIONS:
                db.add(Role(name=name, description=description))
            db.commit()

        if db.query(User).count() == 0:
            seed_demo_data(db)
    finally:
        db.close()


def seed_demo_data(db) -> None:
    roles = {r.name: r for r in db.query(Role).all()}

    demo_users = [
        ("patient@caregate.demo", "Sarah", "Mitchell", RoleName.PATIENT),
        ("doctor@caregate.demo", "James", "Chen", RoleName.PROVIDER),
        ("lab@caregate.demo", "Maria", "Rodriguez", RoleName.LAB),
        ("insurer@caregate.demo", "David", "Thompson", RoleName.INSURER),
        ("admin@caregate.demo", "Alex", "Rivera", RoleName.ADMIN),
    ]

    users: dict[str, User] = {}
    for email, first, last, role_name in demo_users:
        user = User(
            email=email,
            password_hash=hash_password("demo1234"),
            first_name=first,
            last_name=last,
            role_id=roles[role_name].id,
        )
        db.add(user)
        db.flush()
        users[role_name] = user

    lab = Laboratory(
        name="Metro Diagnostics",
        code="METRO-DX",
        address="100 Healthcare Blvd, Demo City",
        phone="555-0100",
    )
    db.add(lab)
    db.flush()

    insurer = Insurer(
        name="HealthFirst Insurance",
        code="HFI",
        phone="555-0200",
        email="support@healthfirst.demo",
        website="https://healthfirst.demo",
    )
    db.add(insurer)
    db.flush()

    patient = Patient(
        user_id=users[RoleName.PATIENT].id,
        date_of_birth=date(1984, 3, 15),
        gender="Female",
        blood_group="O+",
        address="42 Demo Lane, Demo City",
        coordination_stage="TESTS_PENDING",
    )
    provider = Provider(
        user_id=users[RoleName.PROVIDER].id,
        specialty="Internal Medicine",
        license_number="MD-DEMO-001",
        hospital="Demo General Hospital",
    )
    db.add_all([patient, provider])
    db.flush()

    db.add(LaboratoryStaff(user_id=users[RoleName.LAB].id, laboratory_id=lab.id, title="Lab Technician"))
    db.add(InsurerStaff(user_id=users[RoleName.INSURER].id, insurer_id=insurer.id, title="Auth Reviewer"))

    visit = Visit(
        patient_id=patient.id,
        provider_id=provider.id,
        visit_date=datetime(2026, 8, 10, 9, 0, tzinfo=timezone.utc),
        visit_type="CONSULTATION",
        status=VisitStatus.COMPLETED,
        chief_complaint="Routine metabolic panel follow-up",
    )
    db.add(visit)
    db.flush()

    order = DiagnosticOrder(
        order_number="ORD-00001",
        visit_id=visit.id,
        patient_id=patient.id,
        provider_id=provider.id,
        laboratory_id=lab.id,
        status=OrderStatus.IN_PROGRESS,
        priority=Priority.NORMAL,
        notes="Fasting lipid panel and HbA1c",
        qr_expires_at=datetime.now(timezone.utc) + timedelta(hours=72),
    )
    db.add(order)
    db.flush()

    test_cbc = DiagnosticTest(
        diagnostic_order_id=order.id,
        test_name="Complete Blood Count",
        test_code="CBC",
        status=TestStatus.REPORT_AVAILABLE,
        completed_at=datetime(2026, 8, 14, 10, 0, tzinfo=timezone.utc),
    )
    test_lipid = DiagnosticTest(
        diagnostic_order_id=order.id,
        test_name="Lipid Panel",
        test_code="LIPID",
        status=TestStatus.IN_PROGRESS,
    )
    db.add_all([test_cbc, test_lipid])
    db.flush()

    db.add(
        Report(
            diagnostic_test_id=test_cbc.id,
            patient_id=patient.id,
            laboratory_id=lab.id,
            file_name="cbc_results_demo.pdf",
            file_path="/uploads/demo/cbc_results_demo.pdf",
            status=ReportStatus.REVIEWED,
            summary="All values within normal limits (demo data).",
        )
    )

    auth = Authorization(
        authorization_number="PA-00001",
        patient_id=patient.id,
        provider_id=provider.id,
        insurer_id=insurer.id,
        visit_id=visit.id,
        procedure="MRI Lumbar Spine",
        status=AuthorizationStatus.UNDER_REVIEW,
        priority=Priority.NORMAL,
        clinical_notes="Persistent lower back pain, conservative treatment failed (demo).",
        estimated_cost=2400.00,
        submitted_at=datetime(2026, 8, 8, 14, 0, tzinfo=timezone.utc),
    )
    db.add(auth)
    db.flush()

    db.add(
        AuthorizationDocument(
            authorization_id=auth.id,
            name="Clinical Notes",
            document_type="CLINICAL_NOTES",
            is_required=True,
            is_provided=True,
        )
    )
    db.add(
        AuthorizationEvidence(
            authorization_id=auth.id,
            evidence_type="IMAGING",
            description="Prior X-ray showing disc degeneration (demo).",
            source="Demo Radiology",
        )
    )

    policy = InsurancePolicy(
        patient_id=patient.id,
        insurer_id=insurer.id,
        policy_number="POL-DEMO-8842",
        group_number="GRP-100",
        effective_date=date(2025, 1, 1),
        expiry_date=date(2026, 12, 31),
        is_primary=True,
    )
    db.add(policy)
    db.flush()

    db.add(
        PolicySection(
            insurance_policy_id=policy.id,
            section_code="IMAGING",
            title="Advanced Imaging Coverage",
            content="MRI requires prior authorization after conservative care trial.",
            coverage_details="80% after deductible for approved procedures.",
        )
    )

    db.add(
        Notification(
            user_id=users[RoleName.PATIENT].id,
            type=NotificationType.REPORT_READY,
            title="Report Available",
            message="Your CBC results are ready for review (demo).",
        )
    )
    db.add(
        Notification(
            user_id=users[RoleName.PATIENT].id,
            type=NotificationType.VISIT_REMINDER,
            title="Lab Appointment Reminder",
            message="Lipid Panel scheduled for Aug 15 at 9:00 AM (demo).",
        )
    )
    db.add(
        Notification(
            user_id=users[RoleName.PATIENT].id,
            type=NotificationType.AUTHORIZATION_UPDATE,
            title="Prior Auth Update",
            message="MRI authorization is under review by your insurer (demo).",
        )
    )

    extra_patients = [
        ("robert.kim@caregate.demo", "Robert", "Kim", date(1968, 1, 22), "DOCTOR_REVIEW"),
        ("emily.watson@caregate.demo", "Emily", "Watson", date(1991, 6, 4), "TESTS_PENDING"),
        ("michael.torres@caregate.demo", "Michael", "Torres", date(1959, 11, 9), "INSURANCE_PENDING"),
        ("lisa.park@caregate.demo", "Lisa", "Park", date(1997, 2, 18), "NEW_PATIENT"),
        ("david.nguyen@caregate.demo", "David", "Nguyen", date(1975, 8, 30), "TREATMENT_PLANNING"),
    ]
    extra_records: list[Patient] = []
    for email, first, last, dob, stage in extra_patients:
        extra_user = User(
            email=email,
            password_hash=hash_password("demo1234"),
            first_name=first,
            last_name=last,
            role_id=roles[RoleName.PATIENT].id,
        )
        db.add(extra_user)
        db.flush()
        extra_patient = Patient(
            user_id=extra_user.id,
            date_of_birth=dob,
            gender="Demo",
            coordination_stage=stage,
        )
        db.add(extra_patient)
        db.flush()
        extra_records.append(extra_patient)

    robert, emily, michael, lisa, david = extra_records

    db.add(
        Visit(
            patient_id=robert.id,
            provider_id=provider.id,
            visit_date=datetime(2026, 8, 22, 10, 30, tzinfo=timezone.utc),
            visit_type="FOLLOW_UP",
            status=VisitStatus.SCHEDULED,
            chief_complaint="Cardiac follow-up (demo)",
        )
    )
    emily_visit = Visit(
        patient_id=emily.id,
        provider_id=provider.id,
        visit_date=datetime(2026, 8, 22, 11, 15, tzinfo=timezone.utc),
        visit_type="NEW_PATIENT",
        status=VisitStatus.SCHEDULED,
        chief_complaint="Thyroid symptoms (demo)",
    )
    db.add(emily_visit)
    db.flush()

    emily_order = DiagnosticOrder(
        order_number="ORD-00002",
        visit_id=emily_visit.id,
        patient_id=emily.id,
        provider_id=provider.id,
        laboratory_id=lab.id,
        status=OrderStatus.PENDING,
        priority=Priority.NORMAL,
        qr_expires_at=datetime.now(timezone.utc) + timedelta(hours=72),
    )
    db.add(emily_order)
    db.flush()
    db.add(
        DiagnosticTest(
            diagnostic_order_id=emily_order.id,
            test_name="Thyroid Panel (TSH, T3, T4)",
            test_code="THYROID",
            status=TestStatus.ORDERED,
        )
    )

    db.add(
        Authorization(
            authorization_number="PA-00002",
            patient_id=emily.id,
            provider_id=provider.id,
            insurer_id=insurer.id,
            procedure="CT Abdomen with Contrast",
            status=AuthorizationStatus.APPROVED,
            priority=Priority.NORMAL,
            estimated_cost=1200.00,
            submitted_at=datetime(2026, 8, 5, 12, 0, tzinfo=timezone.utc),
            decided_at=datetime(2026, 8, 6, 15, 0, tzinfo=timezone.utc),
            decision_notes="Approved (demo).",
        )
    )
    db.add(
        Authorization(
            authorization_number="PA-00003",
            patient_id=michael.id,
            provider_id=provider.id,
            insurer_id=insurer.id,
            procedure="Physical Therapy (12 sessions)",
            status=AuthorizationStatus.DOCUMENTATION_REQUIRED,
            priority=Priority.NORMAL,
            estimated_cost=1800.00,
            submitted_at=datetime(2026, 8, 12, 9, 0, tzinfo=timezone.utc),
        )
    )
    db.add(
        Authorization(
            authorization_number="PA-00004",
            patient_id=robert.id,
            provider_id=provider.id,
            insurer_id=insurer.id,
            procedure="Cardiac Catheterization",
            status=AuthorizationStatus.SUBMITTED,
            priority=Priority.HIGH,
            estimated_cost=8500.00,
            submitted_at=datetime(2026, 8, 14, 8, 0, tzinfo=timezone.utc),
        )
    )
    db.add(
        Authorization(
            authorization_number="PA-00005",
            patient_id=lisa.id,
            provider_id=provider.id,
            insurer_id=insurer.id,
            procedure="Specialist Referral — Endocrinology",
            status=AuthorizationStatus.DENIED,
            priority=Priority.NORMAL,
            estimated_cost=350.00,
            submitted_at=datetime(2026, 8, 6, 10, 0, tzinfo=timezone.utc),
            decided_at=datetime(2026, 8, 7, 16, 0, tzinfo=timezone.utc),
            decision_notes="Does not meet medical necessity criteria (demo).",
        )
    )

    db.commit()


if __name__ == "__main__":
    init_db()
    print("Database initialized and seeded with demo data.")
