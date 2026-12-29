"""Tablas iniciales"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "crm_contactos",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("nombre", sa.String(length=120), nullable=False),
        sa.Column("empresa", sa.String(length=120), nullable=False),
        sa.Column("notas", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_table(
        "leads",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nombre", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("empresa", sa.String(length=120), nullable=False),
        sa.Column("mensaje", sa.Text(), nullable=False),
        sa.Column(
            "estado",
            sa.Enum(
                "nuevo",
                "cualificado",
                "sincronizado",
                "en_seguimiento",
                "cerrado",
                name="estadolead",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("puntuacion", sa.Integer(), nullable=True),
        sa.Column(
            "categoria",
            sa.Enum(
                "caliente",
                "templado",
                "frio",
                name="categoria",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=True,
        ),
        sa.Column("resumen", sa.Text(), nullable=False),
        sa.Column("motivo", sa.Text(), nullable=False),
        sa.Column("crm_id", sa.String(length=60), nullable=True),
        sa.Column(
            "creado", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.CheckConstraint("puntuacion BETWEEN 0 AND 100", name="puntuacion_valida"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index(op.f("ix_leads_estado"), "leads", ["estado"], unique=False)
    op.create_table(
        "mensajes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("lead_id", sa.Integer(), nullable=False),
        sa.Column(
            "tipo",
            sa.Enum(
                "respuesta",
                "seguimiento",
                name="tipomensaje",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("asunto", sa.String(length=200), nullable=False),
        sa.Column("cuerpo", sa.Text(), nullable=False),
        sa.Column(
            "creado", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column("enviado", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["lead_id"],
            ["leads.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_mensajes_lead_id"), "mensajes", ["lead_id"], unique=False)
    op.create_table(
        "tareas",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("agente", sa.String(length=40), nullable=False),
        sa.Column("titulo", sa.String(length=200), nullable=False),
        sa.Column("lead_id", sa.Integer(), nullable=True),
        sa.Column(
            "estado",
            sa.Enum(
                "en_cola",
                "en_curso",
                "terminada",
                "fallida",
                name="estadotarea",
                native_enum=False,
                create_constraint=True,
                length=20,
            ),
            nullable=False,
        ),
        sa.Column("fase", sa.String(length=40), nullable=False),
        sa.Column("intentos", sa.Integer(), nullable=False),
        sa.Column("error", sa.Text(), nullable=False),
        sa.Column(
            "creada", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column(
            "disponible",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "actualizada",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("inicio", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fin", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["lead_id"],
            ["leads.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_tareas_estado"), "tareas", ["estado"], unique=False)
    op.create_index(op.f("ix_tareas_lead_id"), "tareas", ["lead_id"], unique=False)
    op.create_index(
        "tarea_abierta_unica",
        "tareas",
        ["agente", "lead_id"],
        unique=True,
        postgresql_where=sa.text("estado IN ('en_cola', 'en_curso')"),
    )


def downgrade() -> None:
    op.drop_index(
        "tarea_abierta_unica",
        table_name="tareas",
        postgresql_where=sa.text("estado IN ('en_cola', 'en_curso')"),
    )
    op.drop_index(op.f("ix_tareas_lead_id"), table_name="tareas")
    op.drop_index(op.f("ix_tareas_estado"), table_name="tareas")
    op.drop_table("tareas")
    op.drop_index(op.f("ix_mensajes_lead_id"), table_name="mensajes")
    op.drop_table("mensajes")
    op.drop_index(op.f("ix_leads_estado"), table_name="leads")
    op.drop_table("leads")
    op.drop_table("crm_contactos")
