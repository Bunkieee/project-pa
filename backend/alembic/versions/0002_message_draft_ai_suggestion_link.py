"""message draft ai suggestion link

Revision ID: 0002_msg_draft_ai_link
Revises: 0001_initial_schema
Create Date: 2026-02-21 00:30:00
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0002_msg_draft_ai_link"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "message_drafts",
        sa.Column("ai_suggestion_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_message_drafts_ai_suggestion_id",
        "message_drafts",
        "ai_suggestions",
        ["ai_suggestion_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_unique_constraint(
        "uq_message_draft_ai_suggestion",
        "message_drafts",
        ["ai_suggestion_id"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_message_draft_ai_suggestion", "message_drafts", type_="unique")
    op.drop_constraint("fk_message_drafts_ai_suggestion_id", "message_drafts", type_="foreignkey")
    op.drop_column("message_drafts", "ai_suggestion_id")
