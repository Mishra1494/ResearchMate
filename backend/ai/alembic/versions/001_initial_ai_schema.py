"""Initialize ai_schema foundation without application tables.

Revision ID: 001_initial_ai_schema
Revises:
Create Date: 2026-12-22 15:00:00+00:00

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "001_initial_ai_schema"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Set ai_schema ownership metadata without creating application tables."""
    op.execute(
        "COMMENT ON SCHEMA ai_schema IS "
        "'ResearchMate AI Backend schema managed by Alembic (Python FastAPI)'"
    )


def downgrade() -> None:
    """Remove ai_schema comment metadata."""
    op.execute("COMMENT ON SCHEMA ai_schema IS NULL")
