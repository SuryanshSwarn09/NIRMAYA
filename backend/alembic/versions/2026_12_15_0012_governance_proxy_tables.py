"""Create governance, command center, delegation, and family proxy tables.

Revision ID: 0012_governance_proxy_tables
Revises: 0011_lgd_administrative_hierarchy_ltree
Create Date: 2026-12-15 17:00:00.000000
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0012_governance_proxy_tables"
down_revision: Union[str, None] = "0011_lgd_administrative_hierarchy_ltree"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    path_col = lambda: sa.Column("jurisdiction_path", sa.String(length=255), nullable=False)

    op.create_table(
        "disease_outbreak_records",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("disease_name", sa.String(length=100), nullable=False),
        sa.Column("disease_category", sa.String(length=50), nullable=False),
        path_col(),
        sa.Column("territory_name", sa.String(length=150), nullable=False),
        sa.Column("incident_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("seven_day_growth_rate_pct", sa.Float(), nullable=False, server_default="0"),
        sa.Column("effective_reproduction_rate_rt", sa.Float(), nullable=False, server_default="1"),
        sa.Column("severity", sa.String(length=20), nullable=False, server_default="normal"),
        sa.Column("cluster_centroid_lat", sa.Float(), nullable=False),
        sa.Column("cluster_centroid_lng", sa.Float(), nullable=False),
        sa.Column("radius_meters", sa.Integer(), nullable=False, server_default="500"),
        sa.Column("first_case_reported_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_case_reported_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_contained", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_disease_outbreak_records_disease_name", "disease_outbreak_records", ["disease_name"])
    op.create_index("ix_disease_outbreak_records_disease_category", "disease_outbreak_records", ["disease_category"])
    op.create_index("ix_disease_outbreak_records_jurisdiction_path", "disease_outbreak_records", ["jurisdiction_path"])
    op.create_index("ix_disease_outbreak_records_severity", "disease_outbreak_records", ["severity"])
    op.create_index("ix_disease_outbreak_records_is_contained", "disease_outbreak_records", ["is_contained"])
    op.create_index("idx_outbreak_path_severity", "disease_outbreak_records", ["jurisdiction_path", "severity"])
    op.create_index("idx_outbreak_path_contained", "disease_outbreak_records", ["jurisdiction_path", "is_contained"])

    op.create_table(
        "facility_resource_telemetry",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("facility_name", sa.String(length=150), nullable=False),
        sa.Column("facility_tier", sa.String(length=50), nullable=False),
        path_col(),
        sa.Column("total_icu_beds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("occupied_icu_beds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("available_icu_beds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("icu_occupancy_pct", sa.Float(), nullable=False, server_default="0"),
        sa.Column("total_ventilator_beds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("available_ventilators", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("oxygen_supported_beds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("available_oxygen_beds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("pediatric_icu_beds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("available_picu_beds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_diverting_admissions", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_facility_resource_telemetry_facility_name", "facility_resource_telemetry", ["facility_name"])
    op.create_index("ix_facility_resource_telemetry_facility_tier", "facility_resource_telemetry", ["facility_tier"])
    op.create_index("ix_facility_resource_telemetry_jurisdiction_path", "facility_resource_telemetry", ["jurisdiction_path"])
    op.create_index("ix_facility_resource_telemetry_is_diverting_admissions", "facility_resource_telemetry", ["is_diverting_admissions"])
    op.create_index("idx_facility_telemetry_path_diverting", "facility_resource_telemetry", ["jurisdiction_path", "is_diverting_admissions"])
    op.create_index("idx_facility_telemetry_occupancy", "facility_resource_telemetry", ["icu_occupancy_pct"])

    op.create_table(
        "public_health_directives",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("issuing_officer_id", sa.String(length=36), nullable=False),
        sa.Column("issuing_officer_designation", sa.String(length=50), nullable=False),
        path_col(),
        sa.Column("territory_name", sa.String(length=150), nullable=False),
        sa.Column("directive_category", sa.String(length=50), nullable=False),
        sa.Column("headline", sa.String(length=200), nullable=False),
        sa.Column("details", sa.String(length=2000), nullable=False),
        sa.Column("affected_population_estimate", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("valid_until", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["issuing_officer_id"], ["user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_public_health_directives_issuing_officer_id", "public_health_directives", ["issuing_officer_id"])
    op.create_index("ix_public_health_directives_jurisdiction_path", "public_health_directives", ["jurisdiction_path"])
    op.create_index("ix_public_health_directives_directive_category", "public_health_directives", ["directive_category"])
    op.create_index("ix_public_health_directives_is_active", "public_health_directives", ["is_active"])
    op.create_index("idx_directive_path_active", "public_health_directives", ["jurisdiction_path", "is_active"])

    op.create_table(
        "administrative_delegations",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("delegator_user_id", sa.String(length=36), nullable=False),
        sa.Column("delegator_designation", sa.String(length=50), nullable=False),
        sa.Column("delegatee_user_id", sa.String(length=36), nullable=False),
        sa.Column("delegatee_designation", sa.String(length=50), nullable=False),
        sa.Column("administrative_unit_id", sa.String(length=36), nullable=False),
        path_col(),
        sa.Column("gov_email", sa.String(length=255), nullable=False),
        sa.Column("aadhaar_verified", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="active"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("delegation_notes", sa.String(length=500), nullable=True),
        sa.Column("audit_hash", sa.String(length=64), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("revocation_reason", sa.String(length=500), nullable=True),
        sa.ForeignKeyConstraint(["delegator_user_id"], ["user.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["delegatee_user_id"], ["user.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["administrative_unit_id"], ["administrative_units.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["revoked_by_user_id"], ["user.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_administrative_delegations_delegator_user_id", "administrative_delegations", ["delegator_user_id"])
    op.create_index("ix_administrative_delegations_delegatee_user_id", "administrative_delegations", ["delegatee_user_id"])
    op.create_index("ix_administrative_delegations_administrative_unit_id", "administrative_delegations", ["administrative_unit_id"])
    op.create_index("ix_administrative_delegations_jurisdiction_path", "administrative_delegations", ["jurisdiction_path"])
    op.create_index("ix_administrative_delegations_gov_email", "administrative_delegations", ["gov_email"])
    op.create_index("ix_administrative_delegations_status", "administrative_delegations", ["status"])
    op.create_index("ix_administrative_delegations_is_active", "administrative_delegations", ["is_active"])
    op.create_index("ix_administrative_delegations_audit_hash", "administrative_delegations", ["audit_hash"])
    op.create_index("idx_delegation_path_active", "administrative_delegations", ["jurisdiction_path", "is_active"])
    op.create_index("idx_delegation_delegatee_active", "administrative_delegations", ["delegatee_user_id", "is_active"])

    op.create_table(
        "delegation_audit_ledger",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("delegation_id", sa.String(length=36), nullable=False),
        sa.Column("action", sa.String(length=20), nullable=False),
        sa.Column("actor_id", sa.String(length=36), nullable=False),
        sa.Column("actor_designation", sa.String(length=50), nullable=False),
        path_col(),
        sa.Column("audit_hash", sa.String(length=64), nullable=False),
        sa.Column("previous_hash", sa.String(length=64), nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["delegation_id"], ["administrative_delegations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["actor_id"], ["user.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_delegation_audit_ledger_delegation_id", "delegation_audit_ledger", ["delegation_id"])
    op.create_index("ix_delegation_audit_ledger_action", "delegation_audit_ledger", ["action"])
    op.create_index("ix_delegation_audit_ledger_actor_id", "delegation_audit_ledger", ["actor_id"])
    op.create_index("ix_delegation_audit_ledger_jurisdiction_path", "delegation_audit_ledger", ["jurisdiction_path"])
    op.create_index("ix_delegation_audit_ledger_audit_hash", "delegation_audit_ledger", ["audit_hash"])
    op.create_index("ix_delegation_audit_ledger_timestamp", "delegation_audit_ledger", ["timestamp"])
    op.create_index("idx_delegation_audit_timestamp", "delegation_audit_ledger", ["timestamp"])

    op.create_table(
        "patient_proxy_relationships",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("guardian_patient_id", sa.String(length=36), nullable=False),
        sa.Column("dependent_patient_id", sa.String(length=36), nullable=False),
        sa.Column("relationship_type", sa.String(length=50), nullable=False),
        sa.Column("verification_tier", sa.String(length=50), nullable=False),
        sa.Column("verification_document_id", sa.String(length=100), nullable=True),
        sa.Column("verification_document_hash", sa.String(length=64), nullable=False),
        sa.Column("access_scope", sa.String(length=50), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("authorized_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("zero_contamination_isolated", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.ForeignKeyConstraint(["guardian_patient_id"], ["patient_profile.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["dependent_patient_id"], ["patient_profile.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_patient_proxy_relationships_guardian_patient_id", "patient_proxy_relationships", ["guardian_patient_id"])
    op.create_index("ix_patient_proxy_relationships_dependent_patient_id", "patient_proxy_relationships", ["dependent_patient_id"])

    op.create_table(
        "proxy_audit_logs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("relationship_id", sa.String(length=36), nullable=False),
        sa.Column("actor_guardian_id", sa.String(length=36), nullable=False),
        sa.Column("target_dependent_id", sa.String(length=36), nullable=False),
        sa.Column("action_performed", sa.String(length=100), nullable=False),
        sa.Column("resource_accessed", sa.String(length=255), nullable=True),
        sa.Column("ip_address", sa.String(length=45), nullable=False, server_default="127.0.0.1"),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("authorized", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.ForeignKeyConstraint(["relationship_id"], ["patient_proxy_relationships.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_proxy_audit_logs_relationship_id", "proxy_audit_logs", ["relationship_id"])
    op.create_index("ix_proxy_audit_logs_actor_guardian_id", "proxy_audit_logs", ["actor_guardian_id"])
    op.create_index("ix_proxy_audit_logs_target_dependent_id", "proxy_audit_logs", ["target_dependent_id"])
    op.create_index("ix_proxy_audit_logs_timestamp", "proxy_audit_logs", ["timestamp"])


def downgrade() -> None:
    op.drop_table("proxy_audit_logs")
    op.drop_table("patient_proxy_relationships")
    op.drop_table("delegation_audit_ledger")
    op.drop_table("administrative_delegations")
    op.drop_table("public_health_directives")
    op.drop_table("facility_resource_telemetry")
    op.drop_table("disease_outbreak_records")
