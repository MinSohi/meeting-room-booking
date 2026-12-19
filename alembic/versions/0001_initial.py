from alembic import op
import sqlalchemy as sa
import hashlib
import secrets

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.create_table("users", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("username", sa.String(64), nullable=False, unique=True), sa.Column("password_hash", sa.String(255), nullable=False), sa.Column("role", sa.String(16), nullable=False, server_default="user"))
    op.create_index("ix_users_username", "users", ["username"], unique=True)
    op.create_table("resources", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("name", sa.String(120), nullable=False, unique=True), sa.Column("capacity", sa.Integer(), nullable=False), sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_table("bookings", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("resource_id", sa.Integer(), sa.ForeignKey("resources.id", ondelete="RESTRICT"), nullable=False), sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False), sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False), sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False), sa.Column("status", sa.String(16), nullable=False, server_default="pending"), sa.Column("comment", sa.Text()), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False), sa.Column("calendar_data_stale", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.create_index("ix_bookings_resource_id", "bookings", ["resource_id"])
    op.create_index("ix_bookings_user_id", "bookings", ["user_id"])
    op.create_index("ix_bookings_user_status", "bookings", ["user_id", "status"])
    op.create_index("ix_bookings_resource_status_start", "bookings", ["resource_id", "status", "starts_at"])
    op.execute("ALTER TABLE bookings ADD CONSTRAINT bookings_no_overlap EXCLUDE USING gist (resource_id WITH =, tstzrange(starts_at, ends_at, '[)') WITH &&) WHERE (status IN ('pending', 'confirmed'))")
    op.create_table("idempotency_keys", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False), sa.Column("key", sa.String(36), nullable=False), sa.Column("request_hash", sa.String(64), nullable=False), sa.Column("booking_id", sa.Integer(), sa.ForeignKey("bookings.id", ondelete="CASCADE"), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False), sa.UniqueConstraint("user_id", "key", name="uq_idempotency_user_key"))
    op.create_table("equipment", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("name", sa.String(80), nullable=False, unique=True), sa.Column("description", sa.String(255)))
    op.create_table("resource_equipment", sa.Column("resource_id", sa.Integer(), sa.ForeignKey("resources.id", ondelete="CASCADE"), primary_key=True), sa.Column("equipment_id", sa.Integer(), sa.ForeignKey("equipment.id", ondelete="CASCADE"), primary_key=True))
    def hash_password(password):
        salt = secrets.token_bytes(16)
        digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
        return f"scrypt${salt.hex()}${digest.hex()}"
    users = [("alice", "alice-secret", "user"), ("bob", "bob-secret", "user"), ("admin", "admin-secret", "admin")]
    conn = op.get_bind()
    for username, password, role in users:
        conn.execute(sa.text("INSERT INTO users (username, password_hash, role) VALUES (:u, :p, :r)"), {"u": username, "p": hash_password(password), "r": role})


def downgrade():
    op.drop_table("resource_equipment")
    op.drop_table("equipment")
    op.drop_table("idempotency_keys")
    op.drop_index("ix_bookings_resource_status_start", table_name="bookings")
    op.drop_index("ix_bookings_user_status", table_name="bookings")
    op.drop_index("ix_bookings_user_id", table_name="bookings")
    op.drop_index("ix_bookings_resource_id", table_name="bookings")
    op.drop_table("bookings")
    op.drop_table("resources")
    op.drop_index("ix_users_username", table_name="users")
    op.drop_table("users")
