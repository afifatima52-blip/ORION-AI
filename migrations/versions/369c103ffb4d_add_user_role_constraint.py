"""add_user_role_constraint

Revision ID: 369c103ffb4d
Revises:
Create Date: 2026-11-27 22:37:04.919304
"""

from typing import Sequence, Union
from alembic import op

revision: str = "369c103ffb4d"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.create_check_constraint(
            "ck_users_valid_role",
            "role IN ('viewer', 'analyst', 'admin')"
        )


def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_constraint(
            "ck_users_valid_role",
            type_="check"
        )
