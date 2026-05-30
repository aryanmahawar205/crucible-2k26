"""seed_testuser

Revision ID: 762fed583060
Revises: 001
Create Date: 2026-05-30 09:39:04.649391

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '762fed583060'
down_revision: Union[str, Sequence[str], None] = '001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(
        "INSERT INTO contestants (handle, api_key) VALUES ('testuser', 'test-key-dev') ON CONFLICT DO NOTHING"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute(
        "DELETE FROM contestants WHERE handle = 'testuser'"
    )
