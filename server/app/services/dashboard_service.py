from calendar import month_abbr
from datetime import date, datetime, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models import (
    AuditLog,
    Authorization,
    AuthorizationStatus,
    DiagnosticOrder,
    DiagnosticTest,
    Notification,
    Patient,
    Priority,
    Provider,
    Report,
    ReportStatus,
    Role,
    RoleName,
    TestStatus,
    User,
    Visit,
)
from app.schemas.dashboard import (
    AdminActivity,
    AdminDashboardData,
    AdminMetric,
    AuthTrendPoint,
    CareJourneyStep,
    CoordinationPatient,
    DashboardResponse,
    DoctorAppointment,
    DoctorStats,
    GrowthPoint,
    InsurerDashboardData,
    InsurerStats,
    LabDashboardData,
    LabOrderRow,
    LabQueueItem,
    LabStats,
    PatientDashboardData,
    PatientNotificationRow,
    PatientStats,
    PatientTestRow,
    PlatformHealth,
    PriorAuthRequestRow,
    PriorAuthSummary,
    ProviderDashboardData,
    UserDistributionItem,
)

STAGE_TO_BOARD = {
    "NEW_PATIENT": "new",
    "TESTS_PENDING": "tests_pending",
    "REPORTS_PENDING": "reports_pending",
    "DOCTOR_REVIEW": "review",
    "TREATMENT_PLANNING": "treatment",
    "INSURANCE_PENDING": "insurance",
    "COMPLETED": "treatment",
}

JOURNEY_STEPS = [
    ("CONSULTATION", "Consultation", "Initial visit with your provider"),
    ("TESTS_ORDERED", "Tests Ordered", "Diagnostic tests have been ordered"),
    ("DIAGNOSTICS", "Diagnostics", "Laboratory visit and testing"),
    ("REPORTS_READY", "Reports Ready", "Awaiting lab results"),
    ("DOCTOR_REVIEW", "Doctor Review", "Follow-up consultation"),
    ("TREATMENT", "Treatment Plan", "Personalized care plan"),
]

STAGE_PROGRESS = {
    "NEW_PATIENT": 0,
    "TESTS_PENDING": 2,
    "REPORTS_PENDING": 3,
    "DOCTOR_REVIEW": 4,
    "TREATMENT_PLANNING": 5,
    "INSURANCE_PENDING": 5,
    "COMPLETED": 6,
}

TERMINAL_TEST = {TestStatus.COMPLETED, TestStatus.REPORT_AVAILABLE, TestStatus.CANCELLED}
OPEN_TEST = {
    TestStatus.ORDERED,
    TestStatus.PENDING,
    TestStatus.SCHEDULED,
    TestStatus.CHECKED_IN,
    TestStatus.IN_PROGRESS,
}
WAITING_TEST = {
    TestStatus.ORDERED,
    TestStatus.PENDING,
    TestStatus.SCHEDULED,
    TestStatus.CHECKED_IN,
}
TEST_DEPARTMENT = {
    "CBC": "Hematology",
    "COMPLETE BLOOD COUNT": "Hematology",
    "LIPID": "Chemistry",
    "LIPID PANEL": "Chemistry",
    "HBA1C": "Chemistry",
    "THYROID": "Chemistry",
    "URINALYSIS": "Chemistry",
    "CARDIAC": "Chemistry",
    "X-RAY": "Radiology",
    "MRI": "Radiology",
    "CT": "Radiology",
}


def _relative_time(value: datetime | None) -> str:
    if value is None:
        return "—"
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    delta = datetime.now(timezone.utc) - value
    minutes = int(delta.total_seconds() // 60)
    if minutes < 1:
        return "just now"
    if minutes < 60:
        return f"{minutes} min ago"
    hours = minutes // 60
    if hours < 24:
        return f"{hours}h ago"
    days = hours // 24
    return f"{days}d ago"


def _iso_date(value: datetime | date | None) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    return value.isoformat()


def _age(dob: date | None) -> int:
    if not dob:
        return 0
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


def _full_name(user: User | None, fallback: str = "Demo Patient") -> str:
    if not user:
        return fallback
    return f"{user.first_name} {user.last_name}".strip()


def _test_ui_status(status: TestStatus) -> str:
    mapping = {
        TestStatus.ORDERED: "ordered",
        TestStatus.PENDING: "ordered",
        TestStatus.SCHEDULED: "scheduled",
        TestStatus.CHECKED_IN: "checked_in",
        TestStatus.IN_PROGRESS: "in_progress",
        TestStatus.COMPLETED: "completed",
        TestStatus.REPORT_AVAILABLE: "report_available",
        TestStatus.CANCELLED: "cancelled",
    }
    return mapping.get(status, "ordered")


def _lab_order_status(test: DiagnosticTest, order: DiagnosticOrder) -> str:
    if order.priority in {Priority.URGENT, Priority.HIGH} and test.status not in TERMINAL_TEST:
        return "urgent"
    return _test_ui_status(test.status)


def _lab_priority(priority: Priority) -> str:
    if priority == Priority.URGENT:
        return "stat"
    if priority == Priority.HIGH:
        return "urgent"
    return "routine"


def _auth_ui_status(status: AuthorizationStatus) -> str:
    mapping = {
        AuthorizationStatus.DRAFT: "submitted",
        AuthorizationStatus.SUBMITTED: "submitted",
        AuthorizationStatus.UNDER_REVIEW: "under_review",
        AuthorizationStatus.DOCUMENTATION_REQUIRED: "documentation_required",
        AuthorizationStatus.APPROVED: "approved",
        AuthorizationStatus.DENIED: "denied",
        AuthorizationStatus.CANCELLED: "cancelled",
        AuthorizationStatus.APPEAL_REQUIRED: "denied",
    }
    return mapping.get(status, "submitted")


def _department_for_test(name: str, code: str | None) -> str:
    haystack = f"{code or ''} {name}".upper()
    for key, dept in TEST_DEPARTMENT.items():
        if key in haystack:
            return dept
    return "General"


def _notification_type(raw: str) -> str:
    if "REPORT" in raw or "TEST_COMPLETED" in raw:
        return "success"
    if "AUTHORIZATION" in raw or "DENIED" in raw:
        return "warning"
    return "info"


def _aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def _last_six_months(now: datetime | None = None) -> list[tuple[str, datetime, datetime]]:
    current = now or datetime.now(timezone.utc)
    year, month = current.year, current.month
    windows: list[tuple[str, datetime, datetime]] = []
    for _ in range(6):
        start = datetime(year, month, 1, tzinfo=timezone.utc)
        if month == 12:
            end = datetime(year + 1, 1, 1, tzinfo=timezone.utc)
        else:
            end = datetime(year, month + 1, 1, tzinfo=timezone.utc)
        windows.append((month_abbr[month], start, end))
        month -= 1
        if month == 0:
            month = 12
            year -= 1
    windows.reverse()
    return windows


def _avg_turnaround(auths: list[Authorization]) -> str:
    hours: list[float] = []
    for auth in auths:
        if auth.status not in {AuthorizationStatus.APPROVED, AuthorizationStatus.DENIED}:
            continue
        start = _aware(auth.submitted_at or auth.created_at)
        end = _aware(auth.decided_at)
        if not start or not end:
            continue
        hours.append((end - start).total_seconds() / 3600)
    if not hours:
        return "—"
    average = sum(hours) / len(hours)
    if average < 24:
        return f"{average:.1f} hours"
    return f"{average / 24:.1f} days"


class DashboardService:
    def __init__(self, db: Session):
        self.db = db

    def get_dashboard(self, user: User) -> DashboardResponse:
        role = user.role.name
        if role == RoleName.PATIENT:
            return DashboardResponse(role="PATIENT", patient=self._patient(user))
        if role == RoleName.PROVIDER:
            return DashboardResponse(role="DOCTOR", provider=self._provider(user))
        if role == RoleName.LAB:
            return DashboardResponse(role="DIAGNOSTIC_STAFF", lab=self._lab(user))
        if role == RoleName.INSURER:
            return DashboardResponse(role="PAYER_STAFF", insurer=self._insurer())
        return DashboardResponse(role="ADMIN", admin=self._admin())

    def _patient(self, user: User) -> PatientDashboardData:
        patient = (
            self.db.query(Patient)
            .options(joinedload(Patient.user))
            .filter(Patient.user_id == user.id)
            .first()
        )
        if not patient:
            return PatientDashboardData(
                stats=PatientStats(active_journeys=0, pending_tests=0, reports_available=0, authorizations=0),
                care_journey_steps=[],
                tests=[],
                notifications=[],
            )

        tests = (
            self.db.query(DiagnosticTest)
            .join(DiagnosticOrder)
            .options(
                joinedload(DiagnosticTest.order).joinedload(DiagnosticOrder.laboratory),
                joinedload(DiagnosticTest.report),
            )
            .filter(DiagnosticOrder.patient_id == patient.id)
            .all()
        )
        reports = self.db.query(Report).filter(Report.patient_id == patient.id).count()
        auths = (
            self.db.query(Authorization)
            .options(joinedload(Authorization.insurer))
            .filter(Authorization.patient_id == patient.id)
            .order_by(Authorization.created_at.desc())
            .all()
        )
        notifications = (
            self.db.query(Notification)
            .filter(Notification.user_id == user.id)
            .order_by(Notification.created_at.desc())
            .limit(10)
            .all()
        )
        latest_order = (
            self.db.query(DiagnosticOrder)
            .filter(DiagnosticOrder.patient_id == patient.id)
            .order_by(DiagnosticOrder.ordered_at.desc())
            .first()
        )
        visit = (
            self.db.query(Visit)
            .options(joinedload(Visit.provider).joinedload(Provider.user))
            .filter(Visit.patient_id == patient.id)
            .order_by(Visit.visit_date.desc())
            .first()
        )

        pending_tests = sum(1 for t in tests if t.status not in TERMINAL_TEST)
        progress = STAGE_PROGRESS.get(patient.coordination_stage, 0)
        steps: list[CareJourneyStep] = []
        for index, (key, label, default_desc) in enumerate(JOURNEY_STEPS):
            if index < progress:
                status = "completed"
            elif index == progress:
                status = "in_progress"
            else:
                status = "pending"
            description = default_desc
            step_date = None
            if key == "CONSULTATION" and visit:
                step_date = _iso_date(visit.visit_date)
                provider_name = _full_name(visit.provider.user if visit.provider else None, "your provider")
                description = f"Initial visit with Dr. {provider_name.split(' ')[-1]}"
            if key == "TESTS_ORDERED" and latest_order:
                step_date = _iso_date(latest_order.ordered_at)
                names = ", ".join(t.test_name for t in tests[:3]) or "Diagnostic tests"
                description = names
            if key == "DIAGNOSTICS" and latest_order and latest_order.laboratory:
                description = f"Lab visit at {latest_order.laboratory.name}"
            steps.append(
                CareJourneyStep(
                    id=str(index + 1),
                    label=label,
                    status=status,
                    date=step_date,
                    description=description,
                )
            )

        test_rows = [
            PatientTestRow(
                id=str(t.id),
                name=t.test_name,
                lab=t.order.laboratory.name if t.order and t.order.laboratory else "Demo Lab",
                status=_test_ui_status(t.status),
                ordered_date=_iso_date(t.order.ordered_at if t.order else None) or "",
                result_date=_iso_date(t.completed_at),
                report_id=str(t.report.id) if t.report else None,
                order_id=str(t.order.id) if t.order else None,
                qr_token=t.order.qr_token if t.order else None,
            )
            for t in tests
        ]

        auth_summary = None
        if auths:
            auth = auths[0]
            auth_summary = PriorAuthSummary(
                procedure=auth.procedure,
                status=_auth_ui_status(auth.status),
                submitted_date=_iso_date(auth.submitted_at or auth.created_at),
                insurer=auth.insurer.name if auth.insurer else "Demo Insurer",
                reference_id=auth.authorization_number,
            )

        return PatientDashboardData(
            stats=PatientStats(
                active_journeys=0 if patient.coordination_stage == "COMPLETED" else 1,
                pending_tests=pending_tests,
                reports_available=reports,
                authorizations=len(auths),
            ),
            care_journey_steps=steps,
            tests=test_rows,
            notifications=[
                PatientNotificationRow(
                    id=str(n.id),
                    title=n.title,
                    message=n.message,
                    time=_relative_time(n.created_at),
                    read=n.is_read,
                    type=_notification_type(n.type.value if hasattr(n.type, "value") else str(n.type)),
                )
                for n in notifications
            ],
            prior_auth_summary=auth_summary,
            qr_token=latest_order.qr_token if latest_order else None,
        )

    def _provider(self, user: User) -> ProviderDashboardData:
        provider = self.db.query(Provider).filter(Provider.user_id == user.id).first()
        patients_query = self.db.query(Patient).options(joinedload(Patient.user))
        if provider:
            patients_query = patients_query.join(Visit, Visit.patient_id == Patient.id, isouter=True).filter(
                (Visit.provider_id == provider.id) | (Patient.coordination_stage.isnot(None))
            )
        patients = patients_query.distinct().all()
        if not patients:
            patients = self.db.query(Patient).options(joinedload(Patient.user)).all()

        coordination: list[CoordinationPatient] = []
        for patient in patients:
            pending = (
                self.db.query(DiagnosticTest)
                .join(DiagnosticOrder)
                .filter(
                    DiagnosticOrder.patient_id == patient.id,
                    DiagnosticTest.status.notin_(list(TERMINAL_TEST)),
                )
                .count()
            )
            latest_visit = (
                self.db.query(Visit)
                .filter(Visit.patient_id == patient.id)
                .order_by(Visit.visit_date.desc())
                .first()
            )
            latest_order = (
                self.db.query(DiagnosticOrder)
                .filter(DiagnosticOrder.patient_id == patient.id)
                .order_by(DiagnosticOrder.ordered_at.desc())
                .first()
            )
            activity_at = None
            for candidate in (latest_order.ordered_at if latest_order else None, latest_visit.visit_date if latest_visit else None, patient.updated_at):
                if candidate and (activity_at is None or candidate > activity_at):
                    activity_at = candidate
            priority = "medium"
            if pending >= 2:
                priority = "high"
            elif pending == 0:
                priority = "low"
            coordination.append(
                CoordinationPatient(
                    id=str(patient.id),
                    name=_full_name(patient.user),
                    age=_age(patient.date_of_birth),
                    stage=STAGE_TO_BOARD.get(patient.coordination_stage, "new"),
                    last_activity=_relative_time(activity_at),
                    priority=priority,
                    tests_pending=pending or None,
                )
            )

        visits = (
            self.db.query(Visit)
            .options(joinedload(Visit.patient).joinedload(Patient.user))
            .order_by(Visit.visit_date.asc())
            .limit(8)
            .all()
        )
        appointments = []
        for visit in visits:
            visit_type = (visit.visit_type or "CONSULTATION").lower()
            if "follow" in visit_type:
                mapped_type = "follow_up"
            elif "new" in visit_type:
                mapped_type = "new_patient"
            else:
                mapped_type = "review"
            local_time = "—"
            if visit.visit_date:
                local_time = visit.visit_date.strftime("%I:%M %p").lstrip("0")
            appointments.append(
                DoctorAppointment(
                    id=str(visit.id),
                    patient_name=_full_name(visit.patient.user if visit.patient else None),
                    time=local_time,
                    type=mapped_type,
                    status="confirmed" if visit.status.value == "COMPLETED" or visit.status.value == "SCHEDULED" else "pending",
                )
            )

        pending_reports = self.db.query(Report).filter(Report.status != ReportStatus.REVIEWED).count()
        tests_awaiting = self.db.query(DiagnosticTest).filter(DiagnosticTest.status.notin_(list(TERMINAL_TEST))).count()
        prior_auths = self.db.query(Authorization).count()

        return ProviderDashboardData(
            stats=DoctorStats(
                todays_patients=len(visits) or len(patients),
                pending_reports=pending_reports,
                tests_awaiting=tests_awaiting,
                prior_auths=prior_auths,
            ),
            appointments=appointments,
            coordination_patients=coordination,
        )

    def _lab(self, user: User) -> LabDashboardData:
        tests = (
            self.db.query(DiagnosticTest)
            .options(
                joinedload(DiagnosticTest.order).joinedload(DiagnosticOrder.patient).joinedload(Patient.user),
                joinedload(DiagnosticTest.order).joinedload(DiagnosticOrder.provider).joinedload(Provider.user),
            )
            .all()
        )
        today = datetime.now(timezone.utc).date()
        pending = sum(1 for t in tests if t.status in WAITING_TEST)
        in_progress = sum(1 for t in tests if t.status == TestStatus.IN_PROGRESS)
        completed_today = sum(
            1
            for t in tests
            if t.status in {TestStatus.COMPLETED, TestStatus.REPORT_AVAILABLE}
            and t.completed_at
            and t.completed_at.date() == today
        )
        urgent = sum(
            1
            for t in tests
            if t.order and t.order.priority in {Priority.HIGH, Priority.URGENT} and t.status not in TERMINAL_TEST
        )

        orders = []
        queues: dict[str, LabQueueItem] = {}
        for test in tests:
            order = test.order
            if not order:
                continue
            patient_name = _full_name(order.patient.user if order.patient else None)
            provider_user = order.provider.user if order.provider else None
            ordered_by = f"Dr. {_full_name(provider_user)}" if provider_user else "Provider"
            check_in = None
            if order.checked_in_at:
                check_in = order.checked_in_at.strftime("%I:%M %p").lstrip("0")
            orders.append(
                LabOrderRow(
                    id=str(test.id),
                    patient_name=patient_name,
                    test_name=test.test_name,
                    ordered_by=ordered_by,
                    status=_lab_order_status(test, order),
                    check_in_time=check_in,
                    priority=_lab_priority(order.priority),
                    qr_token=order.qr_token,
                )
            )
            dept = _department_for_test(test.test_name, test.test_code)
            bucket = queues.setdefault(
                dept,
                LabQueueItem(id=dept.lower(), department=dept, waiting=0, in_progress=0, completed_today=0),
            )
            if test.status in WAITING_TEST:
                bucket.waiting += 1
            elif test.status == TestStatus.IN_PROGRESS:
                bucket.in_progress += 1
            elif test.status in {TestStatus.COMPLETED, TestStatus.REPORT_AVAILABLE}:
                bucket.completed_today += 1

        if not queues:
            for name in ("Hematology", "Chemistry", "Radiology", "Microbiology"):
                queues[name] = LabQueueItem(id=name.lower(), department=name, waiting=0, in_progress=0, completed_today=0)

        return LabDashboardData(
            stats=LabStats(
                pending_orders=pending,
                in_progress=in_progress,
                completed_today=completed_today,
                urgent_orders=urgent,
            ),
            orders=orders,
            queues=list(queues.values()),
        )

    def _insurer(self) -> InsurerDashboardData:
        auths = (
            self.db.query(Authorization)
            .options(
                joinedload(Authorization.patient).joinedload(Patient.user),
                joinedload(Authorization.provider).joinedload(Provider.user),
            )
            .order_by(Authorization.created_at.desc())
            .all()
        )
        today = datetime.now(timezone.utc).date()
        pending_review = sum(
            1
            for a in auths
            if a.status in {AuthorizationStatus.SUBMITTED, AuthorizationStatus.UNDER_REVIEW, AuthorizationStatus.DOCUMENTATION_REQUIRED}
        )
        approved_today = sum(
            1 for a in auths if a.status == AuthorizationStatus.APPROVED and a.decided_at and a.decided_at.date() == today
        )
        denied_today = sum(
            1 for a in auths if a.status == AuthorizationStatus.DENIED and a.decided_at and a.decided_at.date() == today
        )
        decided = [a for a in auths if a.status in {AuthorizationStatus.APPROVED, AuthorizationStatus.DENIED}]
        approval_rate = "0%"
        if decided:
            approved = sum(1 for a in decided if a.status == AuthorizationStatus.APPROVED)
            approval_rate = f"{round(approved / len(decided) * 100)}%"

        requests = [
            PriorAuthRequestRow(
                id=a.authorization_number,
                authorization_id=str(a.id),
                patient_name=_full_name(a.patient.user if a.patient else None),
                provider=f"Dr. {_full_name(a.provider.user if a.provider else None)}",
                procedure=a.procedure,
                status=_auth_ui_status(a.status),
                submitted_date=_iso_date(a.submitted_at or a.created_at),
                urgency="urgent" if a.priority in {Priority.HIGH, Priority.URGENT} else "standard",
                amount=float(a.estimated_cost or 0),
            )
            for a in auths
        ]

        # Live trend from decided authorizations in the last six months.
        trend = []
        for label, start, end in _last_six_months():
            approved = 0
            denied = 0
            for auth in auths:
                decided = _aware(auth.decided_at)
                if not decided or decided < start or decided >= end:
                    continue
                if auth.status == AuthorizationStatus.APPROVED:
                    approved += 1
                elif auth.status == AuthorizationStatus.DENIED:
                    denied += 1
            trend.append(AuthTrendPoint(month=label, approved=approved, denied=denied))

        return InsurerDashboardData(
            stats=InsurerStats(
                pending_review=pending_review,
                approved_today=approved_today,
                denied_today=denied_today,
                avg_turnaround=_avg_turnaround(auths),
                approval_rate=approval_rate,
            ),
            requests=requests,
            auth_trend=trend,
        )

    def _admin(self) -> AdminDashboardData:
        patient_count = self.db.query(Patient).count()
        user_count = self.db.query(User).count()
        pending_tests = self.db.query(DiagnosticTest).filter(DiagnosticTest.status.notin_(list(TERMINAL_TEST))).count()
        reports = self.db.query(Report).count()
        auths = self.db.query(Authorization).count()
        decided = self.db.query(Authorization).filter(
            Authorization.status.in_([AuthorizationStatus.APPROVED, AuthorizationStatus.DENIED])
        ).count()
        approved = self.db.query(Authorization).filter(Authorization.status == AuthorizationStatus.APPROVED).count()
        approval_rate = f"{round(approved / decided * 100)}%" if decided else "0%"
        active_journeys = self.db.query(Patient).filter(Patient.coordination_stage != "COMPLETED").count()

        named = self.db.query(Role.name, func.count(User.id)).join(User, User.role_id == Role.id).group_by(Role.name).all()
        label_map = {
            RoleName.PATIENT: "Patients",
            RoleName.PROVIDER: "Providers",
            RoleName.LAB: "Lab Staff",
            RoleName.INSURER: "Insurers",
            RoleName.ADMIN: "Admins",
        }
        distribution = []
        for role_name, count in named:
            distribution.append(
                UserDistributionItem(
                    role=label_map.get(role_name, str(role_name)),
                    count=count,
                    percentage=round((count / user_count) * 100, 1) if user_count else 0,
                )
            )

        logs = self.db.query(AuditLog).options(joinedload(AuditLog.user)).order_by(AuditLog.created_at.desc()).limit(8).all()
        activity = [
            AdminActivity(
                id=str(log.id),
                action=log.action.replace("_", " ").title(),
                user=_full_name(log.user, "System"),
                timestamp=_relative_time(log.created_at),
                type="user" if log.user_id else "system",
            )
            for log in logs
        ]
        if not activity:
            activity = []

        monthly_growth = []
        for label, _start, end in _last_six_months():
            monthly_growth.append(
                GrowthPoint(
                    month=label,
                    users=self.db.query(User).filter(User.created_at < end).count(),
                )
            )

        return AdminDashboardData(
            stats=[
                AdminMetric(label="Total Patients", value=patient_count, change="—", trend="neutral"),
                AdminMetric(label="Active Care Journeys", value=active_journeys, change="—", trend="neutral"),
                AdminMetric(label="Pending Tests", value=pending_tests, change="—", trend="neutral"),
                AdminMetric(label="Reports Processed", value=reports, change="—", trend="neutral"),
                AdminMetric(label="Active Authorizations", value=auths, change="—", trend="neutral"),
                AdminMetric(label="Approval Rate", value=approval_rate, change="—", trend="neutral"),
            ],
            monthly_growth=monthly_growth,
            user_distribution=distribution,
            platform_health=PlatformHealth(
                uptime="—",
                api_latency="—",
                active_users=user_count,
                error_rate="—",
            ),
            recent_activity=activity,
        )
