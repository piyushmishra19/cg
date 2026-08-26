from typing import Optional

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel


class CamelModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)


class PatientStats(CamelModel):
    active_journeys: int
    pending_tests: int
    reports_available: int
    authorizations: int


class CareJourneyStep(CamelModel):
    id: str
    label: str
    status: str
    date: Optional[str] = None
    description: Optional[str] = None


class PatientTestRow(CamelModel):
    id: str
    name: str
    lab: str
    status: str
    ordered_date: str
    result_date: Optional[str] = None
    report_id: Optional[str] = None
    order_id: Optional[str] = None
    qr_token: Optional[str] = None


class PatientNotificationRow(CamelModel):
    id: str
    title: str
    message: str
    time: str
    read: bool
    type: str


class PriorAuthSummary(CamelModel):
    procedure: str
    status: str
    submitted_date: Optional[str] = None
    insurer: str
    reference_id: str


class PatientDashboardData(CamelModel):
    stats: PatientStats
    care_journey_steps: list[CareJourneyStep]
    tests: list[PatientTestRow]
    notifications: list[PatientNotificationRow]
    prior_auth_summary: Optional[PriorAuthSummary] = None
    qr_token: Optional[str] = None


class DoctorStats(CamelModel):
    todays_patients: int
    pending_reports: int
    tests_awaiting: int
    prior_auths: int


class CoordinationPatient(CamelModel):
    id: str
    name: str
    age: int
    stage: str
    last_activity: str
    priority: str
    tests_pending: Optional[int] = None


class DoctorAppointment(CamelModel):
    id: str
    patient_name: str
    time: str
    type: str
    status: str


class ProviderDashboardData(CamelModel):
    stats: DoctorStats
    appointments: list[DoctorAppointment]
    coordination_patients: list[CoordinationPatient]


class LabStats(CamelModel):
    pending_orders: int
    in_progress: int
    completed_today: int
    urgent_orders: int


class LabOrderRow(CamelModel):
    id: str
    patient_name: str
    test_name: str
    ordered_by: str
    status: str
    check_in_time: Optional[str] = None
    priority: str
    qr_token: str


class LabQueueItem(CamelModel):
    id: str
    department: str
    waiting: int
    in_progress: int
    completed_today: int


class LabDashboardData(CamelModel):
    stats: LabStats
    orders: list[LabOrderRow]
    queues: list[LabQueueItem]


class InsurerStats(CamelModel):
    pending_review: int
    approved_today: int
    denied_today: int
    avg_turnaround: str
    approval_rate: str


class PriorAuthRequestRow(CamelModel):
    id: str
    authorization_id: str
    patient_name: str
    provider: str
    procedure: str
    status: str
    submitted_date: Optional[str] = None
    urgency: str
    amount: float


class AuthTrendPoint(CamelModel):
    month: str
    approved: int
    denied: int


class InsurerDashboardData(CamelModel):
    stats: InsurerStats
    requests: list[PriorAuthRequestRow]
    auth_trend: list[AuthTrendPoint]


class AdminMetric(CamelModel):
    label: str
    value: str | int
    change: str
    trend: str


class AdminActivity(CamelModel):
    id: str
    action: str
    user: str
    timestamp: str
    type: str


class UserDistributionItem(CamelModel):
    role: str
    count: int
    percentage: float


class GrowthPoint(CamelModel):
    month: str
    users: int


class PlatformHealth(CamelModel):
    uptime: str
    api_latency: str
    active_users: int
    error_rate: str


class AdminDashboardData(CamelModel):
    stats: list[AdminMetric]
    monthly_growth: list[GrowthPoint]
    user_distribution: list[UserDistributionItem]
    platform_health: PlatformHealth
    recent_activity: list[AdminActivity]


class DashboardResponse(CamelModel):
    role: str
    patient: Optional[PatientDashboardData] = None
    provider: Optional[ProviderDashboardData] = None
    lab: Optional[LabDashboardData] = None
    insurer: Optional[InsurerDashboardData] = None
    admin: Optional[AdminDashboardData] = None

