import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    and_,
    event,
    inspect,
    text,
)
from sqlalchemy.orm import Session, foreign, validates
from sqlalchemy.orm.attributes import NO_VALUE

from app.extensions import db

_EMAIL_WHITESPACE = "".join(
    chr(codepoint)
    for codepoint in (
        9,
        10,
        11,
        12,
        13,
        28,
        29,
        30,
        31,
        32,
        133,
        160,
        5760,
        *range(8192, 8203),
        8232,
        8233,
        8239,
        8287,
        12288,
    )
)


def normalize_email(value):
    if not isinstance(value, str):
        raise TypeError("email_normalized deve ser uma string")
    return value.strip(_EMAIL_WHITESPACE).lower()


class UserAccount(db.Model):
    __tablename__ = "user_accounts"
    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'suspended', 'closed')",
            name="ck_user_accounts_status",
        ),
    )

    id = db.Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    status = db.Column(String, nullable=False)
    display_name = db.Column(Text, nullable=True)
    created_at = db.Column(DateTime(timezone=True), nullable=False)
    updated_at = db.Column(DateTime(timezone=True), nullable=False)

    emails = db.relationship("AccountEmail", back_populates="account")
    auth_identities = db.relationship("AuthIdentity", back_populates="account")


class AccountEmail(db.Model):
    """Email records must be changed through this model's controlled methods.

    Business code must not write this column with bulk updates or SQL text.
    SQL text bypasses ORM validation and the scoped ORM bulk-update guard; direct
    database writes are outside the application's normalization contract.
    """

    __tablename__ = "account_emails"
    __table_args__ = (
        UniqueConstraint(
            "account_id",
            "email_normalized",
            name="uq_account_emails_account_email",
        ),
        UniqueConstraint(
            "id",
            "account_id",
            name="uq_account_emails_id_account",
        ),
        CheckConstraint(
            "(status = 'pending' AND verified_at IS NULL) OR "
            "(status = 'confirmed' AND verified_at IS NOT NULL)",
            name="ck_account_emails_status_verification",
        ),
        Index(
            "uq_account_emails_confirmed_global",
            "email_normalized",
            unique=True,
            postgresql_where=text("verified_at IS NOT NULL"),
            sqlite_where=text("verified_at IS NOT NULL"),
        ),
        Index(
            "uq_account_emails_primary_per_account",
            "account_id",
            unique=True,
            postgresql_where=text("is_primary = true"),
            sqlite_where=text("is_primary = true"),
        ),
    )

    id = db.Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    account_id = db.Column(
        Uuid(as_uuid=True),
        db.ForeignKey("user_accounts.id"),
        nullable=False,
    )
    email_normalized = db.Column(String, nullable=False)
    status = db.Column(String, nullable=False)
    verified_at = db.Column(DateTime(timezone=True), nullable=True)
    is_primary = db.Column(db.Boolean, nullable=False    )

    account = db.relationship("UserAccount", back_populates="emails")

    @validates("email_normalized")
    def normalize_email(self, _key, value):
        state = inspect(self)
        if (state.persistent or state.detached) and not getattr(
            self, "_email_change_allowed", False
        ):
            raise ValueError("Use change_email() para alterar um endereço pendente")
        return normalize_email(value)

    def change_email(self, value):
        if self.status != "pending":
            raise ValueError(
                "Endereço confirmado deve ser substituído por um novo registro pendente"
            )
        self._email_change_allowed = True
        try:
            self.email_normalized = value
        finally:
            self._email_change_allowed = False

    def confirm(self, confirmed_at=None):
        if self.status != "pending" or self.verified_at is not None:
            raise ValueError("Somente e-mails pendentes podem ser confirmados")

        self._confirmation_in_progress = True
        try:
            self.status = "confirmed"
            self.verified_at = confirmed_at or datetime.now(UTC)
        finally:
            self._confirmation_in_progress = False


class AuthIdentity(db.Model):
    __tablename__ = "auth_identities"
    __table_args__ = (
        UniqueConstraint(
            "id",
            "provider",
            name="uq_auth_identities_id_provider",
        ),
        UniqueConstraint(
            "account_id",
            "provider",
            name="uq_auth_identities_account_provider",
        ),
        UniqueConstraint(
            "issuer",
            "subject",
            name="uq_auth_identities_issuer_subject",
        ),
        ForeignKeyConstraint(
            ["account_email_id", "account_id"],
            ["account_emails.id", "account_emails.account_id"],
            name="fk_auth_identities_email_account",
        ),
        CheckConstraint(
            "provider IN ('local', 'google', 'microsoft')",
            name="ck_auth_identities_provider",
        ),
        CheckConstraint(
            "identity_status IN ('pending_verification', 'active', 'revoked')",
            name="ck_auth_identities_status",
        ),
        CheckConstraint(
            "(provider = 'local' AND account_email_id IS NOT NULL "
            "AND issuer IS NULL AND subject IS NULL) OR "
            "(provider IN ('google', 'microsoft') AND issuer IS NOT NULL "
            "AND subject IS NOT NULL)",
            name="ck_auth_identities_provider_fields",
        ),
    )

    id = db.Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    account_id = db.Column(
        Uuid(as_uuid=True),
        db.ForeignKey("user_accounts.id"),
        nullable=False,
    )
    account_email_id = db.Column(Uuid(as_uuid=True), nullable=True)
    provider = db.Column(String, nullable=False)
    identity_status = db.Column(String, nullable=False)
    issuer = db.Column(String, nullable=True)
    subject = db.Column(String, nullable=True)

    account = db.relationship("UserAccount", back_populates="auth_identities")
    email = db.relationship(
        "AccountEmail",
        primaryjoin=lambda: and_(
            foreign(AuthIdentity.account_email_id) == AccountEmail.id,
            AuthIdentity.account_id == AccountEmail.account_id,
        ),
        viewonly=True,
    )
    local_credential = db.relationship(
        "LocalCredential",
        back_populates="auth_identity",
        uselist=False,
    )


class LocalCredential(db.Model):
    __tablename__ = "local_credentials"
    __table_args__ = (
        ForeignKeyConstraint(
            ["auth_identity_id", "provider"],
            ["auth_identities.id", "auth_identities.provider"],
            name="fk_local_credentials_local_identity",
        ),
        CheckConstraint(
            "provider = 'local'",
            name="ck_local_credentials_local_provider",
        ),
        CheckConstraint(
            "password_hash_argon2id LIKE '$argon2id$%'",
            name="ck_local_credentials_argon2id_hash",
        ),
    )

    auth_identity_id = db.Column(Uuid(as_uuid=True), primary_key=True)
    provider = db.Column(
        String,
        nullable=False,
        default="local",
        server_default="local",
    )
    password_hash_argon2id = db.Column(String(255), nullable=False)
    password_changed_at = db.Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
    )

    auth_identity = db.relationship(
        "AuthIdentity",
        back_populates="local_credential",
    )

    @validates("password_hash_argon2id")
    def validate_password_hash(self, _key, value):
        if not isinstance(value, str) or not value.startswith("$argon2id$"):
            raise ValueError("Credenciais locais devem conter somente hash Argon2id")
        return value


class AccountSecurityToken(db.Model):
    __tablename__ = "account_security_tokens"
    __table_args__ = (
        UniqueConstraint(
            "token_hash",
            name="uq_account_security_tokens_token_hash",
        ),
        ForeignKeyConstraint(
            ["account_email_id", "account_id"],
            ["account_emails.id", "account_emails.account_id"],
            name="fk_account_security_tokens_email_account",
        ),
        CheckConstraint(
            "purpose IN ('email_verification', 'password_reset')",
            name="ck_account_security_tokens_purpose",
        ),
        CheckConstraint(
            "length(token_hash) = 64",
            name="ck_account_security_tokens_hash_length",
        ),
        CheckConstraint(
            "consumed_at IS NULL OR invalidated_at IS NULL",
            name="ck_account_security_tokens_single_terminal_state",
        ),
    )

    id = db.Column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    account_id = db.Column(
        Uuid(as_uuid=True),
        db.ForeignKey("user_accounts.id"),
        nullable=False,
    )
    account_email_id = db.Column(Uuid(as_uuid=True), nullable=False)
    purpose = db.Column(String, nullable=False)
    token_hash = db.Column(String(64), nullable=False)
    expires_at = db.Column(DateTime(timezone=True), nullable=False)
    consumed_at = db.Column(DateTime(timezone=True), nullable=True)
    invalidated_at = db.Column(DateTime(timezone=True), nullable=True)

    @validates("token_hash")
    def validate_token_hash(self, _key, value):
        if (
            not isinstance(value, str)
            or len(value) != 64
            or any(character not in "0123456789abcdef" for character in value)
        ):
            raise ValueError("Token deve ser armazenado como hash SHA-256")
        return value


@event.listens_for(AccountEmail.status, "set", active_history=True)
def prevent_email_status_regression(target, value, oldvalue, _initiator):
    confirming = getattr(target, "_confirmation_in_progress", False)
    if oldvalue == "confirmed" and value != "confirmed":
        raise ValueError("Um e-mail confirmado não pode voltar a pendente")
    if value == "confirmed" and not confirming:
        raise ValueError("Use confirm() para confirmar um endereço de e-mail")


@event.listens_for(AccountEmail.verified_at, "set", active_history=True)
def prevent_confirmed_at_mutation(target, value, oldvalue, _initiator):
    confirming = getattr(target, "_confirmation_in_progress", False)
    has_previous_timestamp = oldvalue is not None and oldvalue is not NO_VALUE
    if has_previous_timestamp and value != oldvalue:
        raise ValueError("A confirmação de um e-mail não pode ser alterada")
    if value is not None and not has_previous_timestamp and not confirming:
        raise ValueError("Use confirm() para registrar a confirmação do e-mail")


@event.listens_for(Session, "do_orm_execute")
def reject_bulk_email_changes(execute_state):
    if not execute_state.is_update:
        return

    statement = execute_state.statement
    mapper = execute_state.bind_arguments.get("mapper")
    if mapper is not AccountEmail.__mapper__:
        return

    # ORM bulk updates bypass attribute validators; use change_email() per instance.
    values = getattr(statement, "_values", None)
    if not values:
        return

    updated_fields = {getattr(key, "key", key) for key in values}
    protected_fields = {"email_normalized", "status", "verified_at"}
    if protected_fields.intersection(updated_fields):
        raise ValueError(
            "Atualização em lote não permitida; use "
            "AccountEmail.change_email() e confirm()"
        )
