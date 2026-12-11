from collections.abc import Callable
from uuid import UUID

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError
from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.accounts.models import AccountEmail, AuthIdentity, UserAccount

MIN_PASSWORD_LENGTH = 12
_password_hasher = PasswordHasher(type=Type.ID)


class PasswordPolicyError(ValueError):
    pass


def validate_password(
    password: str,
    *,
    compromised_password_checker: Callable[[str], bool] | None = None,
) -> None:
    if not isinstance(password, str):
        raise TypeError("A senha deve ser uma string")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise PasswordPolicyError(
            f"A senha deve ter pelo menos {MIN_PASSWORD_LENGTH} caracteres"
        )
    if compromised_password_checker is not None and compromised_password_checker(
        password
    ):
        raise PasswordPolicyError("A senha é comprometida ou extremamente comum")


def hash_password(
    password: str,
    *,
    compromised_password_checker: Callable[[str], bool] | None = None,
) -> str:
    validate_password(
        password,
        compromised_password_checker=compromised_password_checker,
    )
    return _password_hasher.hash(password)


def verify_password_hash(encoded_hash: str, password: str) -> bool:
    """Verify only the cryptographic password/hash pair; this does not authenticate.

    Expected invalid hashes and wrong passwords return False. Unexpected failures
    are allowed to propagate.
    """
    if not isinstance(encoded_hash, str) or not encoded_hash.startswith("$argon2id$"):
        return False
    if not isinstance(password, str):
        return False
    try:
        return _password_hasher.verify(encoded_hash, password)
    except InvalidHashError:
        return False
    except VerificationError:
        return False


def is_local_identity_currently_eligible(
    session: Session,
    auth_identity_id: UUID,
) -> bool:
    """Read local identity/account/email state visible to this session's transaction.

    The SQL query reads persisted state rather than relying on possibly stale ORM
    relationships. This is only a state check, not authorization to complete login.
    A concurrent change can occur after the query, so the future authentication flow
    must apply an explicit transaction/concurrency policy as well as other requirements.
    """
    statement = (
        select(AuthIdentity.id)
        .join(UserAccount, AuthIdentity.account_id == UserAccount.id)
        .join(
            AccountEmail,
            and_(
                AuthIdentity.account_email_id == AccountEmail.id,
                AuthIdentity.account_id == AccountEmail.account_id,
            ),
        )
        .where(
            AuthIdentity.id == auth_identity_id,
            AuthIdentity.provider == "local",
            AuthIdentity.identity_status == "active",
            UserAccount.status == "active",
            AccountEmail.status == "confirmed",
            AccountEmail.verified_at.is_not(None),
            AccountEmail.is_primary.is_(True),
        )
        .limit(1)
    )
    return session.execute(statement).scalar_one_or_none() is not None
