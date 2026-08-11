"""initial schema

Revision ID: 20260825_0001
Revises:
Create Date: 2026-08-25
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision = "20260825_0001"
down_revision = None
branch_labels = None
depends_on = None

userrole = postgresql.ENUM(
    "admin",
    "provider",
    "customer",
    name="userrole",
    create_type=False,
)

servicestatus = postgresql.ENUM(
    "active",
    "inactive",
    name="servicestatus",
    create_type=False,
)

bookingstatus = postgresql.ENUM(
    "pending",
    "confirmed",
    "completed",
    "cancelled",
    "rejected",
    name="bookingstatus",
    create_type=False,
)

paymentstatus = postgresql.ENUM(
    "pending",
    "paid",
    "failed",
    "refunded",
    name="paymentstatus",
    create_type=False,
)

discounttype = postgresql.ENUM(
    "percent",
    "fixed",
    name="discounttype",
    create_type=False,
)


def upgrade():
    bind = op.get_bind()

    for enum in [
        userrole,
        servicestatus,
        bookingstatus,
        paymentstatus,
        discounttype,
    ]:
        enum.create(bind, checkfirst=True)

    inspector = sa.inspect(bind)
    tables = inspector.get_table_names()
    if "users" in tables:
        if "coupons" not in tables:
            op.create_table(
                "coupons",
                sa.Column("id", sa.Integer(), primary_key=True),
                sa.Column("code", sa.String(50), nullable=False),
                sa.Column("description", sa.String(255), nullable=True),
                sa.Column("discount_type", discounttype, nullable=False),
                sa.Column("discount_value", sa.Numeric(10, 2), nullable=False),
                sa.Column(
                    "min_booking_amount",
                    sa.Numeric(10, 2),
                    nullable=False,
                    server_default="0",
                ),
                sa.Column("max_redemptions", sa.Integer(), nullable=True),
                sa.Column(
                    "redeemed_count", sa.Integer(), nullable=False, server_default="0"
                ),
                sa.Column("starts_at", sa.DateTime(timezone=True), nullable=True),
                sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True),
                sa.Column(
                    "is_active", sa.Boolean(), nullable=False, server_default=sa.true()
                ),
                sa.Column(
                    "created_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=True
                ),
                sa.Column(
                    "created_at",
                    sa.DateTime(timezone=True),
                    server_default=sa.func.now(),
                    nullable=False,
                ),
                sa.Column(
                    "updated_at",
                    sa.DateTime(timezone=True),
                    server_default=sa.func.now(),
                    nullable=False,
                ),
                sa.Column(
                    "is_deleted",
                    sa.Boolean(),
                    nullable=False,
                    server_default=sa.false(),
                ),
            )
            op.create_index(op.f("ix_coupons_code"), "coupons", ["code"], unique=True)
            op.create_index(op.f("ix_coupons_created_by"), "coupons", ["created_by"])
            op.create_index(op.f("ix_coupons_is_active"), "coupons", ["is_active"])
            op.create_index(op.f("ix_coupons_is_deleted"), "coupons", ["is_deleted"])
        booking_cols = (
            {column["name"] for column in inspector.get_columns("bookings")}
            if "bookings" in tables
            else set()
        )
        if "bookings" in tables and "coupon_id" not in booking_cols:
            op.add_column(
                "bookings", sa.Column("coupon_id", sa.Integer(), nullable=True)
            )
            op.create_foreign_key(
                "fk_bookings_coupon_id_coupons",
                "bookings",
                "coupons",
                ["coupon_id"],
                ["id"],
            )
            op.create_index(op.f("ix_bookings_coupon_id"), "bookings", ["coupon_id"])
        if "bookings" in tables and "discount_amount" not in booking_cols:
            op.add_column(
                "bookings",
                sa.Column(
                    "discount_amount",
                    sa.Numeric(10, 2),
                    nullable=False,
                    server_default="0",
                ),
            )
        if "bookings" in tables and "final_amount" not in booking_cols:
            op.add_column(
                "bookings", sa.Column("final_amount", sa.Numeric(10, 2), nullable=True)
            )
            op.execute(
                "UPDATE bookings SET final_amount = total_amount WHERE final_amount IS NULL"
            )
            op.alter_column("bookings", "final_amount", nullable=False)
        if "bookings" in tables and "reminder_sent" not in booking_cols:
            op.add_column(
                "bookings",
                sa.Column(
                    "reminder_sent",
                    sa.Boolean(),
                    nullable=False,
                    server_default=sa.false(),
                ),
            )
            op.create_index(
                op.f("ix_bookings_reminder_sent"), "bookings", ["reminder_sent"]
            )
        return
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("full_name", sa.String(150), nullable=False),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("phone", sa.String(20), nullable=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("role", userrole, nullable=False),
        sa.Column("profile_image", sa.String(500), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("is_deleted", sa.Boolean(), nullable=False),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)
    op.create_index(op.f("ix_users_role"), "users", ["role"])
    op.create_index(op.f("ix_users_is_deleted"), "users", ["is_deleted"])
    op.create_table(
        "services",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "provider_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False
        ),
        sa.Column("name", sa.String(180), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("category", sa.String(100), nullable=False),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.Column("price", sa.Numeric(10, 2), nullable=False),
        sa.Column("status", servicestatus, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("is_deleted", sa.Boolean(), nullable=False),
    )
    for name in ["provider_id", "name", "category", "price", "status", "is_deleted"]:
        op.create_index(op.f(f"ix_services_{name}"), "services", [name])
    op.create_table(
        "service_images",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "service_id",
            sa.Integer(),
            sa.ForeignKey("services.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("file_name", sa.String(255), nullable=False),
        sa.Column("file_path", sa.String(500), nullable=False),
        sa.Column("content_type", sa.String(100), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index(
        op.f("ix_service_images_service_id"), "service_images", ["service_id"]
    )
    op.create_table(
        "provider_availability",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "provider_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False
        ),
        sa.Column("available_date", sa.Date(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("slot_duration", sa.Integer(), nullable=False),
        sa.Column("is_available", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint("end_time > start_time", name="ck_availability_time"),
    )
    op.create_index(
        op.f("ix_provider_availability_provider_id"),
        "provider_availability",
        ["provider_id"],
    )
    op.create_index(
        op.f("ix_provider_availability_available_date"),
        "provider_availability",
        ["available_date"],
    )
    op.create_table(
        "coupons",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(50), nullable=False),
        sa.Column("description", sa.String(255), nullable=True),
        sa.Column("discount_type", discounttype, nullable=False),
        sa.Column("discount_value", sa.Numeric(10, 2), nullable=False),
        sa.Column("min_booking_amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("max_redemptions", sa.Integer(), nullable=True),
        sa.Column("redeemed_count", sa.Integer(), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("is_deleted", sa.Boolean(), nullable=False),
    )
    op.create_index(op.f("ix_coupons_code"), "coupons", ["code"], unique=True)
    op.create_index(op.f("ix_coupons_created_by"), "coupons", ["created_by"])
    op.create_index(op.f("ix_coupons_is_active"), "coupons", ["is_active"])
    op.create_index(op.f("ix_coupons_is_deleted"), "coupons", ["is_deleted"])
    op.create_table(
        "bookings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("booking_code", sa.String(30), nullable=False),
        sa.Column(
            "customer_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False
        ),
        sa.Column(
            "service_id", sa.Integer(), sa.ForeignKey("services.id"), nullable=False
        ),
        sa.Column(
            "provider_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False
        ),
        sa.Column(
            "coupon_id", sa.Integer(), sa.ForeignKey("coupons.id"), nullable=True
        ),
        sa.Column("appointment_date", sa.Date(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("total_amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("discount_amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("final_amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("status", bookingstatus, nullable=False),
        sa.Column("cancellation_reason", sa.Text(), nullable=True),
        sa.Column("reminder_sent", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("is_deleted", sa.Boolean(), nullable=False),
    )
    for name in [
        "booking_code",
        "customer_id",
        "service_id",
        "provider_id",
        "coupon_id",
        "appointment_date",
        "status",
        "reminder_sent",
        "is_deleted",
    ]:
        op.create_index(
            op.f(f"ix_bookings_{name}"),
            "bookings",
            [name],
            unique=name == "booking_code",
        )
    op.create_table(
        "payments",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "booking_id", sa.Integer(), sa.ForeignKey("bookings.id"), nullable=False
        ),
        sa.Column("amount", sa.Numeric(10, 2), nullable=False),
        sa.Column("method", sa.String(50), nullable=False),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", paymentstatus, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index(
        op.f("ix_payments_booking_id"), "payments", ["booking_id"], unique=True
    )
    op.create_table(
        "reviews",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "booking_id", sa.Integer(), sa.ForeignKey("bookings.id"), nullable=False
        ),
        sa.Column(
            "customer_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False
        ),
        sa.Column(
            "provider_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False
        ),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("review", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("is_deleted", sa.Boolean(), nullable=False),
        sa.CheckConstraint("rating BETWEEN 1 AND 5", name="ck_rating_range"),
    )
    op.create_index(
        op.f("ix_reviews_booking_id"), "reviews", ["booking_id"], unique=True
    )
    op.create_index(op.f("ix_reviews_customer_id"), "reviews", ["customer_id"])
    op.create_index(op.f("ix_reviews_provider_id"), "reviews", ["provider_id"])
    op.create_index(op.f("ix_reviews_is_deleted"), "reviews", ["is_deleted"])
    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("title", sa.String(180), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("notification_type", sa.String(50), nullable=False),
        sa.Column("is_read", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("is_deleted", sa.Boolean(), nullable=False),
    )
    op.create_index(op.f("ix_notifications_user_id"), "notifications", ["user_id"])
    op.create_index(
        op.f("ix_notifications_notification_type"),
        "notifications",
        ["notification_type"],
    )
    op.create_index(op.f("ix_notifications_is_read"), "notifications", ["is_read"])
    op.create_index(
        op.f("ix_notifications_is_deleted"), "notifications", ["is_deleted"]
    )


def downgrade():
    for table in [
        "notifications",
        "reviews",
        "payments",
        "bookings",
        "coupons",
        "provider_availability",
        "service_images",
        "services",
        "users",
    ]:
        op.drop_table(table)
    bind = op.get_bind()
    for enum in [discounttype, paymentstatus, bookingstatus, servicestatus, userrole]:
        enum.drop(bind, checkfirst=True)
