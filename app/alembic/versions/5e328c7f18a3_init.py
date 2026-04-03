"""init

Revision ID: 5e328c7f18a3
Revises: bceab45e4cbd
Create Date: 2025-10-09 03:43:36.412366

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from alembic import op
import sqlalchemy as sa



# revision identifiers, used by Alembic.
revision: str = '5e328c7f18a3'
down_revision: Union[str, None] = 'bceab45e4cbd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# alembic revision -m "device_os check constraint"

def upgrade():
    # device_os тек Android немесе iOS
    op.create_check_constraint(
        "ck_device_os_allowed_values",
        "device",
        "device_os IN ('Android','iOS')"
    )

def downgrade():
    op.drop_constraint(
        "ck_device_os_allowed_values",
        "device",
        type_="check"
    )
