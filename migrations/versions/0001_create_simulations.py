from alembic import op
import sqlalchemy as sa

revision = "0001_create_simulations"
down_revision = None
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        "simulations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("initial_velocity", sa.Float(), nullable=False),
        sa.Column("angle", sa.Float(), nullable=False),
        sa.Column("y_initial", sa.Float(), nullable=False),
        sa.Column("gravity", sa.Float(), nullable=False),
        sa.Column("flight_time", sa.Float(), nullable=False),
        sa.Column("horizontal_range", sa.Float(), nullable=False),
        sa.Column("impact_speed", sa.Float(), nullable=False),
        sa.Column("max_height", sa.Float(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_simulations_id"),
        "simulations",
        ["id"],
        unique=False,
    )

    op.create_table(
        "trajectory_points",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("x", sa.Float(), nullable=False),
        sa.Column("y", sa.Float(), nullable=False),
        sa.Column("time", sa.Float(), nullable=False),
        sa.Column("simulation_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["simulation_id"], ["simulations.id"]),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("trajectory_points")
    op.drop_index(op.f("ix_simulations_id"), table_name="simulations")
    op.drop_table("simulations")