import hashlib
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import event, func, select

from app import create_app
from app.accounts.credentials import (
    PasswordPolicyError,
    is_local_identity_currently_eligible,
    verify_password_hash,
)
from app.accounts.models import (
    AccountEmail,
    AccountSecurityToken,
    AuthIdentity,
    LocalCredential,
    UserAccount,
)
from app.accounts.registration import (
    EmailAlreadyRegisteredError,
    RegistrationValidationError,
    register_account,
)
from app.extensions import db


@pytest.fixture
def app_context():
    app = create_app("testing")
    with app.app_context():
        @event.listens_for(db.engine, "connect")
        def enable_sqlite_foreign_keys(connection, _record):
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


def test_register_account_creates_local_account_and_pending_email(app_context):
    result = register_account(
        "  Ana Silva  ",
        "Ana@Example.com",
        "  frase Unicode válida 🔐  ",
        password_confirmation="  frase Unicode válida 🔐  ",
    )

    account = db.session.get(UserAccount, result.account_id)
    email = db.session.get(AccountEmail, result.account_email_id)
    identity = db.session.get(AuthIdentity, result.auth_identity_id)
    credential = db.session.get(LocalCredential, result.auth_identity_id)

    assert account.status == "active"
    assert account.display_name == "Ana Silva"
    assert email.account_id == account.id
    assert email.email_normalized == "ana@example.com"
    assert email.status == "pending"
    assert email.verified_at is None
    assert email.is_primary is False
    assert identity.account_id == account.id
    assert identity.account_email_id == email.id
    assert identity.provider == "local"
    assert identity.identity_status == "pending_verification"
    assert credential.auth_identity_id == identity.id
    assert verify_password_hash(
        credential.password_hash_argon2id,
        "  frase Unicode válida 🔐  ",
    )
    assert credential.password_hash_argon2id != "  frase Unicode válida 🔐  "


def test_register_account_normalizes_email(app_context):
    result = register_account(
        "Pessoa",
        " \u00a0Pessoa+tag@Example.COM\t",
        "a sufficiently long passphrase",
        password_confirmation="a sufficiently long passphrase",
    )

    email = db.session.get(AccountEmail, result.account_email_id)
    assert email.email_normalized == "pessoa+tag@example.com"


def test_register_account_rejects_short_password(app_context):
    with pytest.raises(PasswordPolicyError, match="pelo menos 12 caracteres"):
        register_account(
            "Pessoa",
            "pessoa@example.com",
            "short pass",
            password_confirmation="short pass",
        )

    assert db.session.scalar(select(func.count(UserAccount.id))) == 0


@pytest.mark.parametrize(
    ("name", "email", "confirmation"),
    [
        ("  ", "pessoa@example.com", "a sufficiently long passphrase"),
        ("Pessoa", "not-an-email", "a sufficiently long passphrase"),
        (
            "Pessoa",
            "pessoa@example.com",
            "a different sufficiently long passphrase",
        ),
    ],
)
def test_register_account_rejects_invalid_data(name, email, confirmation, app_context):
    with pytest.raises(RegistrationValidationError):
        register_account(
            name,
            email,
            "a sufficiently long passphrase",
            password_confirmation=confirmation,
        )

    assert db.session.scalar(select(func.count(UserAccount.id))) == 0


def test_register_account_rejects_email_confirmed_on_another_account(app_context):
    account = UserAccount(
        status="active",
        display_name="Existing",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    email = AccountEmail(
        account=account,
        email_normalized="taken@example.com",
        status="pending",
        is_primary=True,
    )
    email.confirm()
    db.session.add(account)
    db.session.commit()

    with pytest.raises(EmailAlreadyRegisteredError):
        register_account(
            "New person",
            "TAKEN@example.com",
            "a sufficiently long passphrase",
            password_confirmation="a sufficiently long passphrase",
        )

    assert db.session.scalar(select(func.count(UserAccount.id))) == 1


def test_verification_token_is_stored_only_as_hash_and_expires_in_30_minutes(
    app_context,
):
    started_at = datetime.now(UTC)
    result = register_account(
        "Pessoa",
        "pessoa@example.com",
        "a sufficiently long passphrase",
        password_confirmation="a sufficiently long passphrase",
    )
    finished_at = datetime.now(UTC)

    token = db.session.execute(
        select(AccountSecurityToken).where(
            AccountSecurityToken.account_email_id == result.account_email_id
        )
    ).scalar_one()
    expected_hash = hashlib.sha256(
        result.verification_token.encode("ascii")
    ).hexdigest()
    expiration = token.expires_at
    if expiration.tzinfo is None:
        expiration = expiration.replace(tzinfo=UTC)

    assert token.purpose == "email_verification"
    assert token.token_hash == expected_hash
    assert result.verification_token not in repr(result)
    assert token.token_hash != result.verification_token
    assert token.consumed_at is None
    assert token.invalidated_at is None
    assert started_at + timedelta(minutes=30) <= expiration
    assert expiration <= finished_at + timedelta(minutes=30)


def test_registration_failure_rolls_back_all_created_records(app_context):
    def fail_before_token_insert(_mapper, _connection, _token):
        raise RuntimeError("simulated token persistence failure")

    event.listen(AccountSecurityToken, "before_insert", fail_before_token_insert)
    try:
        with pytest.raises(RuntimeError, match="simulated token persistence failure"):
            register_account(
                "Pessoa",
                "pessoa@example.com",
                "a sufficiently long passphrase",
                password_confirmation="a sufficiently long passphrase",
            )
    finally:
        event.remove(
            AccountSecurityToken,
            "before_insert",
            fail_before_token_insert,
        )

    assert db.session.scalar(select(func.count(UserAccount.id))) == 0
    assert db.session.scalar(select(func.count(AccountEmail.id))) == 0
    assert db.session.scalar(select(func.count(AuthIdentity.id))) == 0
    assert db.session.scalar(select(func.count(LocalCredential.auth_identity_id))) == 0
    assert db.session.scalar(select(func.count(AccountSecurityToken.id))) == 0


def test_pending_email_cannot_authenticate(app_context):
    result = register_account(
        "Pessoa",
        "pessoa@example.com",
        "a sufficiently long passphrase",
        password_confirmation="a sufficiently long passphrase",
    )

    assert not is_local_identity_currently_eligible(
        db.session,
        result.auth_identity_id,
    )
