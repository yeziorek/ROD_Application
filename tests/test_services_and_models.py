from __future__ import annotations
from datetime import date
from decimal import Decimal
from pathlib import Path
from sqlalchemy.orm import Session

from rod_manager.infra.db import get_engine, create_session
import rod_manager.infra.sync_events  # noqa: F401 ensure event listeners registered
from rod_manager.domain import models
from rod_manager.security.passwords import hash_password
from rod_manager.services.media import price_reading, compute_consumption, compute_total
from rod_manager.infra.backup import create_encrypted_backup
from rod_manager.services.gardeners import GardenersService
from rod_manager.services.plots import PlotsService
from rod_manager.services.base import ValidationError
import pytest
from rod_manager.security.auth import create_user, AuthError
from rod_manager.domain.models import Permission, Role, User


def setup_db(tmp_path: Path) -> Session:
    engine = get_engine(tmp_path / "test.sqlite")
    models.Base.metadata.create_all(engine)
    return create_session(tmp_path / "test.sqlite")


def test_user_role_permission_relationships(tmp_path, monkeypatch):
    monkeypatch.setenv("ROD_SQLITE_PATH", str(tmp_path / "test.sqlite"))
    session = setup_db(tmp_path)
    # Create permissions
    p_view = models.Permission(code="dzialki.read")
    p_edit = models.Permission(code="dzialki.write")
    session.add_all([p_view, p_edit])
    role = models.Role(name="admin")
    role.permissions.extend([p_view, p_edit])
    user = models.User(username="u1", password_hash=hash_password("Passw0rd!"))
    user.roles.append(role)
    session.add_all([role, user])
    session.commit()
    fetched = session.query(models.User).filter_by(username="u1").one()
    assert fetched.roles[0].name == "admin"
    codes = {perm.code for perm in fetched.roles[0].permissions}
    assert {"dzialki.read", "dzialki.write"} <= codes


def test_media_pricing_logic(tmp_path, monkeypatch):
    monkeypatch.setenv("ROD_SQLITE_PATH", str(tmp_path / "test.sqlite"))
    session = setup_db(tmp_path)
    # Seed rate history
    session.add(models.MediaCena(typ_media="WODA", cena=2.50, data_od=date(2024,1,1)))
    session.commit()
    result = price_reading(session, "001", "WODA", Decimal("10"), Decimal("18"), date(2024,5,1))
    assert result["consumption"] == Decimal("8")
    assert result["total"] == Decimal("20.00")
    # Edge: consumption compute separate
    assert compute_consumption(Decimal("0"), Decimal("0")) == Decimal("0")
    assert compute_total(Decimal("1.234"), Decimal("2")) == Decimal("2.47")


def test_backup_retention(tmp_path, monkeypatch):
    monkeypatch.setenv("ROD_SQLITE_PATH", str(tmp_path / "db.sqlite"))
    monkeypatch.setenv("ROD_BACKUP_DIR", str(tmp_path / "backups"))
    monkeypatch.setenv("ROD_KEY_FILE", str(tmp_path / "key.bin"))
    monkeypatch.setenv("ROD_BACKUP_RETAIN", "2")
    # Touch sqlite file
    db_file = tmp_path / "db.sqlite"
    db_file.write_text("test")
    # Create three backups with fixed timestamps
    create_encrypted_backup(db_file, ts="20240101000000")
    create_encrypted_backup(db_file, ts="20240101000001")
    create_encrypted_backup(db_file, ts="20240101000002")
    backups = sorted((tmp_path / "backups").glob("*.enc"))
    assert len(backups) == 2
    names = [b.name for b in backups]
    assert "backup_20240101000001.zip.enc" in names
    assert "backup_20240101000002.zip.enc" in names


def test_crud_services_audit(tmp_path, monkeypatch):
    monkeypatch.setenv("ROD_SQLITE_PATH", str(tmp_path / "db.sqlite"))
    session = setup_db(tmp_path)
    gsvc = GardenersService(session, models.Dzialkowiec)
    from datetime import date as _d
    gardener = gsvc.create({
        'numer': 10,
        'imie': 'Adam',
        'drugieimie': None,
        'nazwisko': 'Nowak',
        'adres': 'Test',
        'kod_pocztowy': '12-345',
        'miasto': 'Miasto',
        'wojewodztwo': 'W',
        'pesel': '01234567890',
    'dataurodzenia': _d(1970,1,1),
        'telefon': '123',
        'email': None,
        'wpzd': False,
    })
    assert gardener.numer == 10
    gsvc.update(10, {'miasto': 'Inne'})
    psvc = PlotsService(session, models.Dzialka)
    psvc.create({'numer': 'A01','rozmiar': 100,'aleja':1,'dzialkowiec':10,'wspoldzialkowiec':None,'pod_zarzadem':False,'jest_prad':True,'jest_woda':False})
    logs = session.query(models.AuditLog).all()
    actions = {l.action for l in logs}
    assert {'create','update'} <= actions
    # Validation error check
    with pytest.raises(ValidationError):
        psvc.create({'numer':'','rozmiar':0,'aleja':1,'dzialkowiec':None,'wspoldzialkowiec':None,'pod_zarzadem':False,'jest_prad':False,'jest_woda':False})


def test_permission_enforcement(tmp_path, monkeypatch):
    monkeypatch.setenv("ROD_SQLITE_PATH", str(tmp_path / "db.sqlite"))
    session = setup_db(tmp_path)
    # create user without permissions
    user = User(username="alice", password_hash=hash_password("Passw0rd!"))
    session.add(user)
    session.commit()
    gsvc = GardenersService(session, models.Dzialkowiec, current_user=user, read_perm="dzialkowcy.read", write_perm="dzialkowcy.write")
    # Should fail create due to missing permission
    with pytest.raises(AuthError):
        gsvc.create({'numer': 99,'imie':'X','drugieimie':None,'nazwisko':'Y','adres':'A','kod_pocztowy':'12-345','miasto':'M','wojewodztwo':'W','pesel':'01234567890','dataurodzenia':date(1970,1,1),'telefon':'1','email':None,'wpzd':False})
    # Grant permission via role
    perm_w = Permission(code="dzialkowcy.write")
    perm_r = Permission(code="dzialkowcy.read")
    role = Role(name="editor")
    role.permissions.extend([perm_w, perm_r])
    user.roles.append(role)
    session.add_all([perm_r, perm_w, role])
    session.commit()
    obj = gsvc.create({'numer': 5,'imie':'A','drugieimie':None,'nazwisko':'B','adres':'A','kod_pocztowy':'12-345','miasto':'M','wojewodztwo':'W','pesel':'01234567890','dataurodzenia':date(1970,1,1),'telefon':'1','email':None,'wpzd':False})
    assert obj.numer == 5


def test_pagination_filter_soft_delete_and_sync_queue(tmp_path, monkeypatch):
    monkeypatch.setenv("ROD_SQLITE_PATH", str(tmp_path / "db.sqlite"))
    session = setup_db(tmp_path)
    gsvc = GardenersService(session, models.Dzialkowiec)
    from datetime import date as _d
    # create multiple gardeners
    for i in range(1, 6):
        gsvc.create({'numer': i,'imie': f'Name{i}','drugieimie':None,'nazwisko':'X','adres':'Addr','kod_pocztowy':'12-345','miasto':'Town','wojewodztwo':'W','pesel': f'0123456789{i}','dataurodzenia': _d(1970,1,1),'telefon':'1','email':None,'wpzd':False})
    first_two = gsvc.list(limit=2, offset=0)
    assert len(first_two) == 2
    filtered = gsvc.list(filters={'imie': 'Name3'})
    assert len(filtered) == 1 and filtered[0].imie == 'Name3'
    # soft delete one
    gsvc.delete(3)
    remaining = [g.numer for g in gsvc.list(limit=10)]
    assert 3 not in remaining
    # include archived should show it
    all_with_archived = [g.numer for g in gsvc.list(limit=10, include_archived=True)]
    assert 3 in all_with_archived
    # diff audit on update
    gsvc.update(2, {'miasto': 'NewTown'})
    audit_rows = session.query(models.AuditLog).filter_by(entity='dzialkowcy', entity_id='2', action='update').all()
    assert audit_rows
    diff_payload = audit_rows[-1].after_json or {}
    assert diff_payload.get('miasto', {}).get('after') == 'NewTown'
    # sync queue entries
    sync_rows = session.query(models.SyncQueue).filter_by(table_name='dzialkowcy').all()
    ops = {r.operation for r in sync_rows}
    assert 'INS' in ops
    assert 'UPD' in ops  # update operation should be recorded


def test_soft_delete_archives_and_excludes(tmp_path, monkeypatch):
    """Ensure soft delete sets archived flag and default list excludes it."""
    monkeypatch.setenv("ROD_SQLITE_PATH", str(tmp_path / "db.sqlite"))
    session = setup_db(tmp_path)
    gsvc = GardenersService(session, models.Dzialkowiec)
    from datetime import date as _d
    gsvc.create({'numer': 42,'imie':'Solo','drugieimie':None,'nazwisko':'Tester','adres':'Addr','kod_pocztowy':'12-345','miasto':'Town','wojewodztwo':'W','pesel':'01234567890','dataurodzenia': _d(1980,1,1),'telefon':'1','email':None,'wpzd':False})
    # sanity: appears in default list
    assert any(g.numer == 42 for g in gsvc.list())
    # soft delete
    gsvc.delete(42)
    # default list should exclude
    assert all(g.numer != 42 for g in gsvc.list())
    # include archived should show it and archived flag True
    archived = [g for g in gsvc.list(include_archived=True) if g.numer == 42]
    assert archived and archived[0].archived is True


def test_plot_soft_delete_and_sync_queue(tmp_path, monkeypatch):
    monkeypatch.setenv("ROD_SQLITE_PATH", str(tmp_path / "db.sqlite"))
    session = setup_db(tmp_path)
    import rod_manager.infra.sync_events  # ensure listeners
    psvc = PlotsService(session, models.Dzialka)
    from datetime import date as _d
    # Need a gardener owner first
    gsvc = GardenersService(session, models.Dzialkowiec)
    gsvc.create({'numer': 7,'imie':'Own','drugieimie':None,'nazwisko':'Er','adres':'Addr','kod_pocztowy':'12-345','miasto':'Town','wojewodztwo':'W','pesel':'01234567890','dataurodzenia': _d(1980,1,1),'telefon':'1','email':None,'wpzd':False})
    psvc.create({'numer': 'P1','rozmiar': 50,'aleja':1,'dzialkowiec':7,'wspoldzialkowiec':None,'pod_zarzadem':False,'jest_prad':True,'jest_woda':True})
    # Soft delete (archive) the plot
    psvc.delete('P1')
    # Default list excludes
    assert all(p.numer != 'P1' for p in psvc.list())
    # Include archived shows and archived flag True
    archived = [p for p in psvc.list(include_archived=True) if p.numer == 'P1']
    assert archived and archived[0].archived is True
    # Sync queue should have INS and ARC (archive recorded distinctly)
    rows = session.query(models.SyncQueue).filter_by(table_name='dzialki', pk='P1').all()
    ops = {r.operation for r in rows}
    assert 'INS' in ops and 'ARC' in ops


def test_gardener_archive_sync_arc_payload(tmp_path, monkeypatch):
    monkeypatch.setenv("ROD_SQLITE_PATH", str(tmp_path / "db.sqlite"))
    session = setup_db(tmp_path)
    import rod_manager.infra.sync_events  # ensure listeners
    gsvc = GardenersService(session, models.Dzialkowiec)
    from datetime import date as _d
    gsvc.create({'numer': 55,'imie':'Arc','drugieimie':None,'nazwisko':'Hiver','adres':'Addr','kod_pocztowy':'12-345','miasto':'Town','wojewodztwo':'W','pesel':'01234567890','dataurodzenia': _d(1980,1,1),'telefon':'1','email':None,'wpzd':False})
    gsvc.delete(55)  # archive
    rows = session.query(models.SyncQueue).filter_by(table_name='dzialkowcy', pk='55').all()
    ops = {r.operation for r in rows}
    assert 'ARC' in ops
    arc_row = next(r for r in rows if r.operation == 'ARC')
    assert arc_row.payload == {"archived": True}
