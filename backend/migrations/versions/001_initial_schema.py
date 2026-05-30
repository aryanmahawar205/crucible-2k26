"""initial schema

Revision ID: 001
Revises:
Create Date: 2024-05-30 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
import uuid

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None

def upgrade() -> None:
    # contestants
    op.create_table('contestants',
    sa.Column('id', postgresql.UUID(as_uuid=True), server_default=sa.text('gen_random_uuid()'), nullable=False),
    sa.Column('handle', sa.Text(), nullable=False),
    sa.Column('api_key', sa.Text(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('api_key'),
    sa.UniqueConstraint('handle')
    )

    # submissions
    op.create_table('submissions',
    sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
    sa.Column('contestant_id', postgresql.UUID(as_uuid=True), nullable=False),
    sa.Column('status', sa.Text(), nullable=False),
    sa.Column('artifact_path', sa.Text(), nullable=True),
    sa.Column('container_id', sa.Text(), nullable=True),
    sa.Column('container_port', sa.Integer(), nullable=True),
    sa.Column('score', sa.Numeric(precision=10, scale=2), nullable=True),
    sa.Column('submitted_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('ready_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('scored_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['contestant_id'], ['contestants.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_submissions_contestant_id_submitted_at_desc', 'submissions', ['contestant_id', sa.text('submitted_at DESC')], unique=False)

    # benchmark_runs
    op.create_table('benchmark_runs',
    sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
    sa.Column('submission_id', postgresql.UUID(as_uuid=True), nullable=False),
    sa.Column('status', sa.Text(), nullable=False),
    sa.Column('concurrency', sa.Integer(), nullable=False),
    sa.Column('rps_target', sa.Integer(), nullable=False),
    sa.Column('duration_sec', sa.Integer(), nullable=False),
    sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('ended_at', sa.DateTime(timezone=True), nullable=True),
    sa.ForeignKeyConstraint(['submission_id'], ['submissions.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_benchmark_runs_submission_id_started_at_desc', 'benchmark_runs', ['submission_id', sa.text('started_at DESC')], unique=False)

    # metrics
    op.create_table('metrics',
    sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
    sa.Column('run_id', postgresql.UUID(as_uuid=True), nullable=False),
    sa.Column('worker_id', sa.Text(), nullable=True),
    sa.Column('latency_ns', sa.BigInteger(), nullable=False),
    sa.Column('http_status', sa.Integer(), nullable=True),
    sa.Column('is_valid', sa.Boolean(), nullable=True),
    sa.Column('error_reason', sa.Text(), nullable=True),
    sa.Column('recorded_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', 'recorded_at') # Add recorded_at to PK for TimescaleDB hypertable
    )
    op.create_index('ix_metrics_run_id_recorded_at_desc', 'metrics', ['run_id', sa.text('recorded_at DESC')], unique=False)

    # run_scores
    op.create_table('run_scores',
    sa.Column('run_id', postgresql.UUID(as_uuid=True), nullable=False),
    sa.Column('p50_latency_ns', sa.BigInteger(), nullable=True),
    sa.Column('p90_latency_ns', sa.BigInteger(), nullable=True),
    sa.Column('p99_latency_ns', sa.BigInteger(), nullable=True),
    sa.Column('avg_tps', sa.Numeric(precision=10, scale=2), nullable=True),
    sa.Column('peak_tps', sa.Numeric(precision=10, scale=2), nullable=True),
    sa.Column('error_rate', sa.Numeric(precision=5, scale=4), nullable=True),
    sa.Column('valid_rate', sa.Numeric(precision=5, scale=4), nullable=True),
    sa.Column('speed_score', sa.Numeric(precision=6, scale=2), nullable=True),
    sa.Column('stability_score', sa.Numeric(precision=6, scale=2), nullable=True),
    sa.Column('correct_score', sa.Numeric(precision=6, scale=2), nullable=True),
    sa.Column('total_score', sa.Numeric(precision=8, scale=2), nullable=True),
    sa.Column('computed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
    sa.ForeignKeyConstraint(['run_id'], ['benchmark_runs.id'], ),
    sa.PrimaryKeyConstraint('run_id')
    )

    # Raw SQL for hypertable and seed data
    op.execute("SELECT create_hypertable('metrics', 'recorded_at', if_not_exists => TRUE);")
    op.execute("INSERT INTO contestants (handle, api_key) VALUES ('testuser', 'test-key-dev');")


def downgrade() -> None:
    op.drop_table('run_scores')
    op.drop_index('ix_metrics_run_id_recorded_at_desc', table_name='metrics')
    op.drop_table('metrics')
    op.drop_index('ix_benchmark_runs_submission_id_started_at_desc', table_name='benchmark_runs')
    op.drop_table('benchmark_runs')
    op.drop_index('ix_submissions_contestant_id_submitted_at_desc', table_name='submissions')
    op.drop_table('submissions')
    op.drop_table('contestants')
