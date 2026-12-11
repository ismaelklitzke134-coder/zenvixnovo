import hashlib
import re
import secrets
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import select

from app.accounts.credentials import hash_password
from app.accounts.models import (
    AccountEmail,
    AccountSecurityToken,
    AuthIdentity,
    LocalCredential,
    UserAccount,
    normalize_email,
)
from app.extensions import db

_EMAIL_ADDRESS_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
_VERIFICATION_TOKEN_PURPOSE = "email_verification"
_VERIFICATION_TOKEN_LIFETIME = timedelta(minutes=30)
_VERIFICATION_TOKEN_BYTES = 32


class RegistrationValidationError(ValueError):
    pass


class EmailAlreadyRegisteredError(RegistrationValidationError):
    pass


@dataclass(frozen=True)
class RegistrationResult:
    account_id: UUID
    account_email_id: UUID
    auth_identity_id: UUID
    verification_token: str = field(repr=False)


def register_account(
    name: str,
    email: str,
    password: str,
    *,
    password_confirmation: str,
) -> RegistrationResult:
    """Create a local account atomically and return its unhashed verification token."""
    display_name, normalized_email = _validate_registration_data(name, email)
    if not isinstance(password_confirmation, str) or password != password_confirmation:
        raise RegistrationValidationError("A confirmação da senha não confere")

    password_hash = hash_password(password)
    verification_token = secrets.token_urlsafe(_VERIFICATION_TOKEN_BYTES)
    verification_token_hash = hashlib.sha256(
        verification_token.encode("ascii")
    ).hexdigest()
    now = datetime.now(UTC)

    session_factory = db.session.session_factory
    with session_factory() as session:
        with session.begin():
            confirmed_email_id = session.execute(
                select(AccountEmail.id).where(
                    AccountEmail.email_normalized == normalized_email,
                    AccountEmail.status == "confirmed",
                    AccountEmail.verified_at.is_not(None),
                )
            ).scalar_one_or_none()
            if confirmed_email_id is not None:
                raise EmailAlreadyRegisteredError(
                    "Endereço já confirmado em outra conta"
                )

            account = UserAccount(
                status="active",
                display_name=display_name,
                created_at=now,
                updated_at=now,
            )
            email_record = AccountEmail(
                account=account,
                email_normalized=normalized_email,
                status="pending",
                verified_at=None,
                is_primary=False,
            )
            session.add(account)
            session.add(email_record)
            session.flush()

            identity = AuthIdentity(
                account=account,
                account_email_id=email_record.id,
                provider="local",
                identity_status="pending_verification",
            )
            session.add(identity)
            session.flush()

            credential = LocalCredential(
                auth_identity=identity,
                password_hash_argon2id=password_hash,
                password_changed_at=now,
            )
            token = AccountSecurityToken(
                account_id=account.id,
                account_email_id=email_record.id,
                purpose=_VERIFICATION_TOKEN_PURPOSE,
                token_hash=verification_token_hash,
                expires_at=now + _VERIFICATION_TOKEN_LIFETIME,
            )
            session.add_all([credential, token])
            session.flush()

            result = RegistrationResult(
                account_id=account.id,
                account_email_id=email_record.id,
                auth_identity_id=identity.id,
                verification_token=verification_token,
            )

    return result


def _validate_registration_data(name: str, email: str) -> tuple[str, str]:
    if not isinstance(name, str) or not name.strip():
        raise RegistrationValidationError("Nome é obrigatório")
    if not isinstance(email, str):
        raise RegistrationValidationError("Endereço de e-mail inválido")

    normalized_email = normalize_email(email)
    if not _EMAIL_ADDRESS_PATTERN.fullmatch(normalized_email):
        raise RegistrationValidationError("Endereço de e-mail inválido")

    return name.strip(), normalized_email
