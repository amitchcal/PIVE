from types import SimpleNamespace
import sys
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend import cli
from backend.storage import Base,Owner,LoginSession,Idea,Score,engine_for
from backend.security import verify
from backend.domain import now
from datetime import timedelta

@pytest.fixture
def local_cli(tmp_path,monkeypatch):
    url='sqlite+pysqlite:///'+str(tmp_path/'cli.db')
    engine=engine_for(url);Base.metadata.create_all(engine)
    monkeypatch.setattr(cli,'Settings',lambda:SimpleNamespace(database_url=url))
    yield engine
    engine.dispose()
def setup_owner(monkeypatch):
    values=iter(['Fictional-cli-test-password1!']*2)
    monkeypatch.setattr(cli,'getpass',lambda _:next(values))
    monkeypatch.setattr(sys,'argv',['cli','create-owner','--email','owner@example.test']);cli.main()
def test_local_owner_setup_and_password_hash(local_cli,monkeypatch):
    setup_owner(monkeypatch)
    with Session(local_cli) as db:
        o=db.scalar(select(Owner));assert o.email=='owner@example.test'
        assert o.password_hash!='Fictional-cli-test-password1!' and verify('Fictional-cli-test-password1!',o.password_hash)
def test_local_reset_revokes_all_sessions(local_cli,monkeypatch):
    setup_owner(monkeypatch)
    with Session(local_cli) as db:
        o=db.scalar(select(Owner));db.add(LoginSession(id='session',owner_id=o.id,csrf_hash='hash',expires_at=now()+timedelta(hours=1)));db.commit()
    values=iter(['Different-fictional-password1!']*2);monkeypatch.setattr(cli,'getpass',lambda _:next(values))
    monkeypatch.setattr(sys,'argv',['cli','reset-password','--email','owner@example.test']);cli.main()
    with Session(local_cli) as db:
        assert not db.scalars(select(LoginSession)).all()
        assert verify('Different-fictional-password1!',db.scalar(select(Owner)).password_hash)
def test_no_duplicate_email(local_cli,monkeypatch):
    setup_owner(monkeypatch)
    with pytest.raises(SystemExit):setup_owner(monkeypatch)
def test_seed_exactly_three_fictional_offers_and_snapshots(local_cli,monkeypatch):
    setup_owner(monkeypatch);monkeypatch.setattr(sys,'argv',['cli','seed']);cli.main()
    with Session(local_cli) as db:
        assert len(db.scalars(select(Idea)).all())==3
        assert all(s.payload['recommendation']=='PARK' for s in db.scalars(select(Score)).all())
        with pytest.raises(ValueError):cli.seed(db,db.scalar(select(Owner)))

@pytest.mark.parametrize('invalid',['','short','x'*257])
def test_invalid_setup_password_reprompts_without_traceback(local_cli,monkeypatch,capsys,invalid):
    good='Fictional-retry-password1!'
    values=iter([invalid,good,good])
    monkeypatch.setattr(cli,'getpass',lambda _:next(values))
    monkeypatch.setattr(sys,'argv',['cli','create-owner','--email','owner@example.test'])
    cli.main()
    output=capsys.readouterr().out
    assert 'Please try again' in output and 'Traceback' not in output
    assert good not in output and (not invalid or invalid not in output)
    with Session(local_cli) as db:assert verify(good,db.scalar(select(Owner)).password_hash)

def test_mismatched_passwords_retry_before_creating_owner(local_cli,monkeypatch,capsys):
    good='Fictional-final-password1!'
    values=iter(['Fictional-first-password1!','Fictional-other-password1!',good,good])
    monkeypatch.setattr(cli,'getpass',lambda _:next(values))
    monkeypatch.setattr(sys,'argv',['cli','create-owner','--email','owner@example.test'])
    cli.main()
    assert 'Passwords did not match' in capsys.readouterr().out
    with Session(local_cli) as db:assert verify(good,db.scalar(select(Owner)).password_hash)

def test_reset_invalid_password_keeps_account_and_sessions_until_valid(local_cli,monkeypatch):
    setup_owner(monkeypatch)
    with Session(local_cli) as db:
        o=db.scalar(select(Owner));db.add(LoginSession(id='existing-session',owner_id=o.id,csrf_hash='hash',expires_at=now()+timedelta(hours=1)));db.commit()
    values=iter(['short','Fictional-reset-password1!','Fictional-reset-password1!'])
    count=0
    def password(_):
        nonlocal count
        count+=1
        if count==2:
            with Session(local_cli) as db:
                assert db.get(LoginSession,'existing-session')
                assert verify('Fictional-cli-test-password1!',db.scalar(select(Owner)).password_hash)
        return next(values)
    monkeypatch.setattr(cli,'getpass',password)
    monkeypatch.setattr(sys,'argv',['cli','reset-password','--email','owner@example.test']);cli.main()
    with Session(local_cli) as db:
        assert not db.scalars(select(LoginSession)).all()
        assert verify('Fictional-reset-password1!',db.scalar(select(Owner)).password_hash)
