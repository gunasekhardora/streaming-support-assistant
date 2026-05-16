"""Create streaming_subscription + idempotent seed row.

Revision ID: 0002_streaming_subscription
Revises: 0001_film_streaming
Create Date: 2025-05-15

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_streaming_subscription"
down_revision: Union[str, Sequence[str], None] = "0001_film_streaming"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "streaming_subscription",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("customer_id", sa.SmallInteger(), nullable=False),
        sa.Column("plan_name", sa.String(length=120), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("auto_renew", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.ForeignKeyConstraint(
            ["customer_id"],
            ["customer.customer_id"],
            name="streaming_subscription_customer_id_fkey",
        ),
    )
    op.create_index(
        "ix_streaming_subscription_customer_id",
        "streaming_subscription",
        ["customer_id"],
        unique=False,
    )

    op.execute(
        sa.text(
            """
            INSERT INTO streaming_subscription
                (customer_id, plan_name, status, start_date, end_date, auto_renew)
            SELECT 1, 'Premium Monthly', 'active', CURRENT_DATE,
                   CURRENT_DATE + INTERVAL '365 days', true
            WHERE EXISTS (SELECT 1 FROM customer WHERE customer_id = 1)
              AND NOT EXISTS (
                SELECT 1 FROM streaming_subscription WHERE customer_id = 1
            );
            """
        )
    )


def downgrade() -> None:
    op.drop_index("ix_streaming_subscription_customer_id", table_name="streaming_subscription")
    op.drop_table("streaming_subscription")
