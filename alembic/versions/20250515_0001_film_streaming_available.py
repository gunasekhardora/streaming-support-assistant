"""Add film.streaming_available (NOT NULL, default false).

Revision ID: 0001_film_streaming
Revises:
Create Date: 2025-05-15

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001_film_streaming"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "film",
        sa.Column(
            "streaming_available",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        schema=None,
    )


def downgrade() -> None:
    op.drop_column("film", "streaming_available")
