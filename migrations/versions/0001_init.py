"""Initial schema

Revision ID: 0001_init
Revises: 
Create Date: 2025-08-12
"""
from __future__ import annotations
from alembic import op
import sqlalchemy as sa

revision = '0001_init'
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    # Core tables
    op.create_table('dzialkowcy',
        sa.Column('numer', sa.Integer, primary_key=True),
        sa.Column('imie', sa.String(50), nullable=False),
        sa.Column('drugieimie', sa.String(50)),
        sa.Column('nazwisko', sa.String(50), nullable=False),
        sa.Column('adres', sa.String(100), nullable=False),
        sa.Column('kod_pocztowy', sa.String(6), nullable=False),
        sa.Column('miasto', sa.String(50), nullable=False),
        sa.Column('wojewodztwo', sa.String(50), nullable=False),
        sa.Column('PESEL', sa.String(11), nullable=False),
        sa.Column('dataurodzenia', sa.Date, nullable=False),
        sa.Column('telefon', sa.String(15), nullable=False),
        sa.Column('email', sa.String(100)),
        sa.Column('wpzd', sa.Boolean, nullable=False, server_default=sa.text('0')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table('dzialki',
        sa.Column('numer', sa.String(4), primary_key=True),
        sa.Column('rozmiar', sa.Integer, nullable=False),
        sa.Column('aleja', sa.Integer, nullable=False),
        sa.Column('dzialkowiec', sa.Integer, sa.ForeignKey('dzialkowcy.numer')),
        sa.Column('wspoldzialkowiec', sa.Integer, sa.ForeignKey('dzialkowcy.numer')),
        sa.Column('pod_zarzadem', sa.Boolean, nullable=False, server_default=sa.text('0')),
        sa.Column('jest_prad', sa.Boolean, nullable=False, server_default=sa.text('0')),
        sa.Column('jest_woda', sa.Boolean, nullable=False, server_default=sa.text('0')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table('media_ceny',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('typ_media', sa.String(20), nullable=False),
        sa.Column('cena', sa.Numeric(10,2), nullable=False),
        sa.Column('data_od', sa.Date, nullable=False),
        sa.Column('data_do', sa.Date),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("typ_media IN ('PRAD_PODSTAWOWY','PRAD_DODATKOWY','WODA')", name='ck_media_typ'),
    )
    op.create_table('media_odczyty',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('dzialka', sa.String(4), sa.ForeignKey('dzialki.numer'), nullable=False),
        sa.Column('typ_media', sa.String(10), nullable=False),
        sa.Column('wartosc', sa.Numeric(10,2), nullable=False),
        sa.Column('data_odczytu', sa.Date, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("typ_media IN ('PRAD','WODA')", name='ck_odczyt_typ'),
        sa.UniqueConstraint('dzialka','typ_media','data_odczytu', name='uq_odczyt_unique'),
    )
    op.create_table('oplaty_skladniki',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('nazwa', sa.String(100), nullable=False),
        sa.Column('opis', sa.String(500)),
        sa.Column('aktywny', sa.Boolean, nullable=False, server_default=sa.text('1')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table('oplaty_stawki',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('skladnik_id', sa.Integer, sa.ForeignKey('oplaty_skladniki.id'), nullable=False),
        sa.Column('rok', sa.Integer, nullable=False),
        sa.Column('wartosc', sa.Numeric(10,2), nullable=False),
        sa.Column('czy_od_metra', sa.Boolean, nullable=False, server_default=sa.text('0')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('skladnik_id','rok', name='uq_stawka_skladnik_rok'),
    )
    op.create_table('platnosci',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('dzialka', sa.String(4), sa.ForeignKey('dzialki.numer'), nullable=False),
        sa.Column('typ_platnosci', sa.String(20), nullable=False),
        sa.Column('kwota', sa.Numeric(10,2), nullable=False),
        sa.Column('data_platnosci', sa.Date, nullable=False),
        sa.Column('rok_rozliczeniowy', sa.Integer, nullable=False),
        sa.Column('odczyt_id', sa.Integer, sa.ForeignKey('media_odczyty.id')),
        sa.Column('status', sa.String(20), nullable=False),
        sa.Column('pozostalo_do_zaplaty', sa.Numeric(10,2), nullable=False, server_default=sa.text('0')),
        sa.Column('platnosc_korygujaca', sa.Integer, sa.ForeignKey('platnosci.id')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("typ_platnosci IN ('MEDIA_PRAD','MEDIA_WODA','SKLADKA','INNE')", name='ck_platnosc_typ'),
        sa.CheckConstraint("status IN ('NOWA','ZAKSIEGOWANA','ANULOWANA')", name='ck_platnosc_status'),
    )
    # Security & audit
    op.create_table('users',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('username', sa.String(50), unique=True, nullable=False),
        sa.Column('password_hash', sa.String(255), nullable=False),
        sa.Column('is_active', sa.Boolean, nullable=False, server_default=sa.text('1')),
        sa.Column('failed_attempts', sa.Integer, nullable=False, server_default=sa.text('0')),
        sa.Column('locked_until', sa.DateTime(timezone=True)),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table('roles',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('name', sa.String(50), unique=True, nullable=False),
        sa.Column('description', sa.String(200)),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_table('permissions',
        sa.Column('code', sa.String(120), primary_key=True),
        sa.Column('description', sa.String(200)),
    )
    op.create_table('user_roles',
        sa.Column('user_id', sa.Integer, sa.ForeignKey('users.id'), primary_key=True),
        sa.Column('role_id', sa.Integer, sa.ForeignKey('roles.id'), primary_key=True),
    )
    op.create_table('role_permissions',
        sa.Column('role_id', sa.Integer, sa.ForeignKey('roles.id'), primary_key=True),
        sa.Column('permission_code', sa.String(120), sa.ForeignKey('permissions.code'), primary_key=True),
    )
    op.create_table('audit_log',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('timestamp', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('user_id', sa.Integer, sa.ForeignKey('users.id')),
        sa.Column('entity', sa.String(100), nullable=False),
        sa.Column('entity_id', sa.String(100), nullable=False),
        sa.Column('action', sa.String(50), nullable=False),
        sa.Column('before_json', sa.JSON),
        sa.Column('after_json', sa.JSON),
    )
    op.create_table('sync_queue',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('table_name', sa.String(100), nullable=False),
        sa.Column('pk', sa.String(100), nullable=False),
        sa.Column('operation', sa.String(10), nullable=False),
        sa.Column('payload', sa.JSON),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint('table_name','pk','operation', name='uq_sync_unique'),
    )

def downgrade():
    for table in [
        'sync_queue','audit_log','role_permissions','user_roles','permissions','roles','users',
        'platnosci','oplaty_stawki','oplaty_skladniki','media_odczyty','media_ceny','dzialki','dzialkowcy'
    ]:
        op.drop_table(table)
