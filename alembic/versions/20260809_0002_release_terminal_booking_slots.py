"""release terminal booking slots

Revision ID: 20260809_0002
Revises: 20260825_0001
Create Date: 2026-08-09
"""

from alembic import op

revision = "20260809_0002"
down_revision = "20260825_0001"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("ALTER TABLE bookings DROP CONSTRAINT IF EXISTS uq_provider_slot")
    op.execute("ALTER TABLE bookings DROP CONSTRAINT IF EXISTS uq_customer_slot")


def downgrade():
    op.create_unique_constraint(
        "uq_provider_slot",
        "bookings",
        ["provider_id", "appointment_date", "start_time"],
    )
    op.create_unique_constraint(
        "uq_customer_slot",
        "bookings",
        ["customer_id", "appointment_date", "start_time"],
    )
