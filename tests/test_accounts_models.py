import uuid
from datetime import UTC, datetime

import pytest
from argon2 import PasswordHasher, Type
from sqlalchemy import event, text, update
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session as OrmSession
from sqlalchemy.schema import CreateIndex, CreateTable

from app import create_app
from app.accounts.credentials import (
    PasswordPolicyError,
    hash_password,
    is_local_identity_currently_eligible,
    validate_password,
    verify_password_hash,
)
from app.accounts.models import (
    AccountEmail,
    AuthIdentity,
    LocalCredential,
    UserAccount,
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


def new_account():
    now = datetime.now(UTC)
    return UserAccount(
        status="active",
        display_name="Pessoa",
        created_at=now,
        updated_at=now,
    )


def new_email(address, *, is_primary=False):
    return AccountEmail(
        email_normalized=address,
        status="pending",
        is_primary=is_primary,
    )


def new_local_identity(*, account=None, identity_status="active"):
    account = account or new_account()
    email = new_email(f"{uuid.uuid4().hex}@example.com", is_primary=True)
    email.id = uuid.uuid4()
    account.emails.append(email)
    email.confirm()
    identity = AuthIdentity(
        account=account,
        account_email_id=email.id,
        provider="local",
        identity_status=identity_status,
    )
    return account, identity


def test_create_account_without_profiles(app_context):
    account = new_account()
    db.session.add(account)
    db.session.commit()

    assert account.id is not None
    assert account.status == "active"
    assert account.emails == []


def test_account_status_is_required_and_limited_to_supported_states(app_context):
    account = new_account()
    account.status = None
    db.session.add(account)

    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()

    account.status = "suspended"
    db.session.add(account)
    db.session.commit()
    assert account.status == "suspended"


def test_account_rejects_unsupported_status(app_context):
    account = new_account()
    account.status = "pending"
    db.session.add(account)

    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_local_credential_stores_argon2id_hash_and_verifies_password(app_context):
    account, identity = new_local_identity()
    password = "correct horse battery"
    credential = LocalCredential(
        auth_identity=identity,
        password_hash_argon2id=hash_password(password),
    )
    db.session.add(account)
    db.session.commit()

    assert credential.auth_identity_id == identity.id
    assert credential.password_hash_argon2id != password
    assert credential.password_hash_argon2id.startswith("$argon2id$")
    assert credential.auth_identity.account_id == account.id
    assert verify_password_hash(credential.password_hash_argon2id, password)
    assert not verify_password_hash(
        credential.password_hash_argon2id,
        "incorrect password",
    )


def test_local_credential_rejects_plaintext_storage(app_context):
    _, identity = new_local_identity()
    with pytest.raises(ValueError, match="somente hash Argon2id"):
        LocalCredential(
            auth_identity=identity,
            password_hash_argon2id="plaintext password",
        )


def test_password_below_minimum_length_is_rejected():
    with pytest.raises(PasswordPolicyError, match="pelo menos 12 caracteres"):
        hash_password("short pass")


def test_password_validation_accepts_spaces_and_passphrases():
    password = "  uma frase senha longa  "

    validate_password(password)
    password_hash = hash_password(password)

    assert password_hash.startswith("$argon2id$")
    assert verify_password_hash(password_hash, password)
    assert not verify_password_hash(password_hash, password.strip())


def test_password_policy_counts_unicode_codepoints():
    valid_password = "é界🙂" * 4
    invalid_password = "é界🙂" * 3 + "é界"

    validate_password(valid_password)
    with pytest.raises(PasswordPolicyError, match="pelo menos 12 caracteres"):
        validate_password(invalid_password)

    encoded_hash = hash_password(valid_password)
    assert verify_password_hash(encoded_hash, valid_password)


def test_password_policy_supports_compromised_password_checker():
    with pytest.raises(PasswordPolicyError, match="comprometida"):
        hash_password(
            "known compromised phrase",
            compromised_password_checker=lambda _password: True,
        )


def test_account_without_local_credential_is_allowed(app_context):
    account = new_account()
    db.session.add(account)
    db.session.commit()

    assert account.auth_identities == []


@pytest.mark.parametrize("provider", ["google", "microsoft"])
def test_external_identity_can_exist_without_local_credential(provider, app_context):
    account = new_account()
    identity = AuthIdentity(
        account=account,
        provider=provider,
        identity_status="active",
        issuer=f"https://{provider}.example",
        subject="external-subject",
    )
    db.session.add(account)
    db.session.commit()

    assert identity.local_credential is None


def test_account_cannot_have_multiple_local_credentials(app_context):
    account, identity = new_local_identity()
    first = LocalCredential(
        auth_identity=identity,
        password_hash_argon2id=hash_password("first valid passphrase"),
    )
    second = LocalCredential(
        auth_identity=identity,
        password_hash_argon2id=hash_password("second valid passphrase"),
    )
    db.session.add_all([account, first, second])

    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


@pytest.mark.parametrize("status", ["suspended", "closed"])
def test_local_identity_is_ineligible_when_account_is_inactive(
    status, app_context
):
    account, identity = new_local_identity()
    account.status = status
    credential = LocalCredential(
        auth_identity=identity,
        password_hash_argon2id=hash_password("valid local passphrase"),
    )
    db.session.add(account)
    db.session.commit()

    assert verify_password_hash(
        credential.password_hash_argon2id,
        "valid local passphrase",
    )
    assert not is_local_identity_currently_eligible(db.session, identity.id)


@pytest.mark.parametrize(
    "encoded_hash",
    [
        "$argon2id$truncated",
        "$argon2id$v=19$m=garbage,t=2,p=1$abc$xyz",
    ],
)
def test_invalid_or_truncated_argon2id_hash_returns_false(encoded_hash):
    assert not verify_password_hash(encoded_hash, "valid passphrase")


def test_incompatible_argon2_variant_is_rejected():
    encoded_hash = PasswordHasher(type=Type.I).hash("valid passphrase")

    assert not verify_password_hash(encoded_hash, "valid passphrase")


def test_auth_identity_requires_existing_account(app_context):
    identity = AuthIdentity(
        account_id=uuid.uuid4(),
        provider="google",
        identity_status="active",
        issuer="https://issuer.example",
        subject="external-subject",
    )
    db.session.add(identity)

    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_local_credential_requires_existing_identity(app_context):
    credential = LocalCredential(
        auth_identity_id=uuid.uuid4(),
        password_hash_argon2id=hash_password("valid passphrase"),
    )
    db.session.add(credential)

    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


@pytest.mark.parametrize("provider", ["google", "microsoft"])
def test_external_identity_cannot_have_local_credential(provider, app_context):
    account = new_account()
    identity = AuthIdentity(
        account=account,
        provider=provider,
        identity_status="active",
        issuer=f"https://{provider}.example",
        subject="external-subject",
    )
    LocalCredential(
        auth_identity=identity,
        password_hash_argon2id=hash_password("valid passphrase"),
    )
    db.session.add(account)

    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_local_auth_identity_requires_local_email_association(app_context):
    account = new_account()
    AuthIdentity(
        account=account,
        provider="local",
        identity_status="active",
    )
    db.session.add(account)

    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_local_identity_eligibility_checks_account_and_identity_email(app_context):
    account, identity = new_local_identity()
    credential = LocalCredential(
        auth_identity=identity,
        password_hash_argon2id=hash_password("valid passphrase"),
    )
    db.session.add(account)
    db.session.commit()

    assert credential.auth_identity_id == identity.id
    assert is_local_identity_currently_eligible(db.session, identity.id)

    identity.identity_status = "revoked"
    db.session.commit()
    assert not is_local_identity_currently_eligible(db.session, identity.id)


def test_local_identity_eligibility_reads_state_changed_by_another_session(
    app_context,
):
    account, identity = new_local_identity()
    db.session.add(account)
    db.session.commit()
    identity_id = identity.id

    first_session = OrmSession(bind=db.engine, expire_on_commit=False)
    second_session = OrmSession(bind=db.engine, expire_on_commit=False)
    try:
        loaded_identity = first_session.get(AuthIdentity, identity_id)
        assert loaded_identity.account.status == "active"
        assert is_local_identity_currently_eligible(first_session, identity_id)

        second_session.execute(
            update(UserAccount)
            .where(UserAccount.id == account.id)
            .values(status="suspended")
        )
        second_session.commit()

        assert loaded_identity.account.status == "active"
        assert not is_local_identity_currently_eligible(
            first_session,
            identity_id,
        )
    finally:
        first_session.close()
        second_session.close()


def test_email_is_associated_with_its_account(app_context):
    account = new_account()
    email = new_email("pessoa@example.com")
    account.emails.append(email)
    db.session.add(account)
    db.session.commit()
    db.session.expire_all()

    loaded_email = db.session.get(AccountEmail, email.id)
    assert loaded_email.account_id == account.id
    assert loaded_email.account.id == account.id
    assert account.id == uuid.UUID(str(account.id))


def test_email_is_normalized_on_assignment(app_context):
    account = new_account()
    email = new_email("  Pessoa@Example.COM  ")
    account.emails.append(email)
    db.session.add(account)
    db.session.commit()

    assert email.email_normalized == "pessoa@example.com"


@pytest.mark.parametrize(
    ("input_email", "expected"),
    [
        ("  Person@Example.COM  ", "person@example.com"),
        ("\tPerson@Example.COM\r\n", "person@example.com"),
        ("\u00a0Person@Example.COM\u3000", "person@example.com"),
        ("  ÄBC@Example.COM  ", "äbc@example.com"),
    ],
)
def test_orm_normalizes_external_whitespace_and_case(
    input_email, expected, app_context
):
    assert new_email(input_email).email_normalized == expected


def test_orm_preserves_provider_specific_parts(app_context):
    email = new_email("  First.Last+tag@Example.COM  ")

    assert email.email_normalized == "first.last+tag@example.com"


def test_change_persisted_pending_email_normalizes_address(app_context):
    account = new_account()
    email = new_email("old@example.com")
    account.emails.append(email)
    db.session.add(account)
    db.session.commit()

    email.change_email(" \u00a0New.Address+tag@Example.COM\t")
    db.session.commit()
    db.session.expire_all()

    assert db.session.get(AccountEmail, email.id).email_normalized == (
        "new.address+tag@example.com"
    )


def test_persisted_pending_email_requires_change_email_method(app_context):
    account = new_account()
    email = new_email("before@example.com")
    account.emails.append(email)
    db.session.add(account)
    db.session.commit()

    with pytest.raises(ValueError, match="Use change_email"):
        email.email_normalized = "after@example.com"

    email.change_email(" After@Example.com ")
    db.session.commit()
    assert email.email_normalized == "after@example.com"


def test_change_email_rejects_duplicate_within_same_account(app_context):
    account = new_account()
    first = new_email("first@example.com")
    second = new_email("second@example.com")
    account.emails.extend([first, second])
    db.session.add(account)
    db.session.commit()

    second.change_email(" FIRST@EXAMPLE.COM ")
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_change_email_to_other_accounts_confirmed_address_stays_pending(
    app_context,
):
    first_account = new_account()
    confirmed = new_email("taken@example.com")
    confirmed.confirm()
    first_account.emails.append(confirmed)

    second_account = new_account()
    pending = new_email("pending@example.com")
    second_account.emails.append(pending)
    db.session.add_all([first_account, second_account])
    db.session.commit()

    pending.change_email(" TAKEN@EXAMPLE.COM ")
    db.session.commit()

    assert pending.email_normalized == "taken@example.com"
    assert pending.status == "pending"
    assert pending.verified_at is None

    pending.confirm()
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_confirmed_email_cannot_be_replaced_in_place(app_context):
    email = new_email("verified@example.com")
    email.confirm()

    with pytest.raises(ValueError, match="novo registro pendente"):
        email.change_email("replacement@example.com")


def test_persisted_confirmed_email_cannot_be_assigned_directly(app_context):
    account = new_account()
    email = new_email("verified@example.com")
    account.emails.append(email)
    db.session.add(account)
    db.session.flush()
    email.confirm()
    db.session.commit()

    with pytest.raises(ValueError, match="Use change_email"):
        email.email_normalized = "replacement@example.com"


def test_confirmed_email_cannot_be_reverted_to_pending(app_context):
    account = new_account()
    email = new_email("verified@example.com")
    account.emails.append(email)
    db.session.add(account)
    db.session.flush()
    email.confirm()
    db.session.commit()

    with pytest.raises(ValueError, match="não pode voltar a pendente"):
        email.status = "pending"


@pytest.mark.parametrize("new_timestamp", [None, datetime(2026, 1, 1, tzinfo=UTC)])
def test_confirmed_email_timestamp_cannot_be_cleared_or_replaced(
    new_timestamp, app_context
):
    account = new_account()
    email = new_email("verified@example.com")
    account.emails.append(email)
    db.session.add(account)
    db.session.flush()
    email.confirm(datetime(2025, 1, 1, tzinfo=UTC))
    db.session.commit()
    original_timestamp = email.verified_at

    with pytest.raises(ValueError, match="não pode ser alterada"):
        email.verified_at = new_timestamp

    assert email.verified_at == original_timestamp


def test_new_pending_email_preserves_existing_confirmed_email(app_context):
    account = new_account()
    confirmed = new_email("old@example.com")
    account.emails.append(confirmed)
    db.session.add(account)
    db.session.flush()
    confirmed.confirm()
    db.session.commit()

    replacement = new_email("new@example.com")
    account.emails.append(replacement)
    db.session.commit()

    assert confirmed.status == "confirmed"
    assert confirmed.verified_at is not None
    assert confirmed.email_normalized == "old@example.com"
    assert replacement.status == "pending"
    assert replacement.verified_at is None


def test_sqlite_direct_write_does_not_normalize_email(app_context):
    account = new_account()
    db.session.add(account)
    db.session.commit()

    email_id = uuid.uuid4()
    db.session.execute(
        text(
            "INSERT INTO account_emails "
            "(id, account_id, email_normalized, status, verified_at, is_primary) "
            "VALUES (:id, :account_id, :email, 'pending', NULL, 0)"
        ),
        {
            "id": email_id.hex,
            "account_id": account.id.hex,
            "email": " Person@Example.com ",
        },
    )
    db.session.commit()

    stored_email = db.session.get(AccountEmail, email_id)
    assert stored_email.email_normalized == " Person@Example.com "


def test_postgresql_schema_keeps_constraints_without_case_normalization(app_context):
    ddl = str(
        CreateTable(AccountEmail.__table__).compile(
            dialect=postgresql.dialect()
        )
    )

    assert "UNIQUE (account_id, email_normalized)" in ddl
    assert "FOREIGN KEY(account_id) REFERENCES user_accounts (id)" in ddl
    assert "ck_account_emails_status_verification" in ddl
    assert "email_normalized VARCHAR NOT NULL" in ddl


def test_postgresql_indexes_keep_required_email_uniqueness(app_context):
    indexes = {
        index.name: str(CreateIndex(index).compile(dialect=postgresql.dialect()))
        for index in AccountEmail.__table__.indexes
    }

    assert "UNIQUE INDEX uq_account_emails_confirmed_global" in indexes[
        "uq_account_emails_confirmed_global"
    ]
    assert "WHERE verified_at IS NOT NULL" in indexes[
        "uq_account_emails_confirmed_global"
    ]
    assert "UNIQUE INDEX uq_account_emails_primary_per_account" in indexes[
        "uq_account_emails_primary_per_account"
    ]
    assert "WHERE is_primary = true" in indexes[
        "uq_account_emails_primary_per_account"
    ]


def test_email_can_be_confirmed(app_context):
    account = new_account()
    email = new_email("pessoa@example.com")
    account.emails.append(email)
    db.session.add(account)
    db.session.flush()
    original_address = email.email_normalized
    assert email.status == "pending"
    assert email.verified_at is None

    email.confirm()
    db.session.commit()

    assert email.status == "confirmed"
    assert email.verified_at is not None
    assert email.email_normalized == original_address


def test_orm_bulk_update_cannot_change_email_normalized(app_context):
    account = new_account()
    email = new_email("before@example.com")
    account.emails.append(email)
    db.session.add(account)
    db.session.commit()

    statement = (
        update(AccountEmail)
        .where(AccountEmail.id == email.id)
        .values(email_normalized=" After@Example.com ")
    )
    with pytest.raises(ValueError, match="use AccountEmail.change_email"):
        db.session.execute(statement)


def test_orm_bulk_update_of_other_fields_still_works(app_context):
    account = new_account()
    email = new_email("before@example.com")
    account.emails.append(email)
    db.session.add(account)
    db.session.commit()

    statement = (
        update(AccountEmail)
        .where(AccountEmail.id == email.id)
        .values(is_primary=True)
    )
    db.session.execute(statement)
    db.session.commit()
    db.session.expire_all()

    stored_email = db.session.get(AccountEmail, email.id)
    assert stored_email.is_primary is True
    assert stored_email.email_normalized == "before@example.com"


def test_confirmed_email_must_be_globally_unique(app_context):
    first = new_account()
    first_email = new_email("pessoa@example.com")
    first_email.confirm()
    first.emails.append(first_email)

    second = new_account()
    second_email = new_email("pessoa@example.com")
    second_email.confirm()
    second.emails.append(second_email)

    db.session.add(first)
    db.session.commit()
    db.session.add(second)

    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_pending_email_cannot_be_confirmed_if_confirmed_by_another_account(
    app_context,
):
    first = new_account()
    first_email = new_email("pessoa@example.com")
    first_email.confirm()
    first.emails.append(first_email)
    db.session.add(first)
    db.session.commit()

    second = new_account()
    pending_email = new_email("pessoa@example.com")
    second.emails.append(pending_email)
    db.session.add(second)
    db.session.commit()

    pending_email.confirm()
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_pending_email_can_exist_on_multiple_accounts(app_context):
    first = new_account()
    first.emails.append(new_email("pessoa@example.com"))
    second = new_account()
    second.emails.append(new_email("pessoa@example.com"))

    db.session.add_all([first, second])
    db.session.commit()

    assert len(first.emails) == 1
    assert len(second.emails) == 1
    assert first.emails[0].verified_at is None
    assert second.emails[0].verified_at is None


def test_pending_email_cannot_be_duplicated_within_same_account(app_context):
    account = new_account()
    account.emails.extend(
        [
            new_email("pessoa@example.com"),
            new_email("  Pessoa@Example.com "),
        ]
    )
    db.session.add(account)

    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_account_cannot_have_more_than_one_primary_email(app_context):
    account = new_account()
    account.emails.extend(
        [
            new_email("primeiro@example.com", is_primary=True),
            new_email("segundo@example.com", is_primary=True),
        ]
    )
    db.session.add(account)

    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


def test_email_requires_an_existing_account(app_context):
    email = new_email("pessoa@example.com")
    email.account_id = uuid.uuid4()
    db.session.add(email)

    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()
