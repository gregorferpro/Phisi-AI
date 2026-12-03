"""
Cuenta de Gmail vinculada con OAuth (una por usuario).

Solo se guarda la dirección y el token de actualización, cifrado con Fernet.
El token nunca se devuelve en ninguna respuesta de la API.
"""

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.models.mailbox_account import GmailAccount


class StoredTokenError(RuntimeError):
    pass


def get_account(db: Session, user_id: int) -> GmailAccount | None:
    return db.scalar(select(GmailAccount).where(GmailAccount.user_id == user_id).limit(1))


def linked_user_ids(db: Session) -> list[int]:
    return list(db.scalars(select(GmailAccount.user_id).where(GmailAccount.user_id.is_not(None))))


def decrypt_refresh_token(settings: Settings, account: GmailAccount) -> str:
    try:
        return Fernet(settings.secret_key).decrypt(account.encrypted_refresh_token.encode()).decode()
    except InvalidToken:
        raise StoredTokenError(
            "No se pudo descifrar el permiso guardado (¿cambió SECRET_KEY?). Vuelva a vincular Gmail."
        )


def save_account(
    db: Session, settings: Settings, user_id: int, email: str, refresh_token: str, scopes: str = ""
) -> GmailAccount:
    db.execute(delete(GmailAccount).where(GmailAccount.user_id == user_id))
    account = GmailAccount(
        user_id=user_id,
        email=email,
        encrypted_refresh_token=Fernet(settings.secret_key).encrypt(refresh_token.encode()).decode(),
        needs_reauth=False,
        scopes=scopes,
    )
    db.add(account)
    db.commit()
    db.refresh(account)
    return account


def mark_needs_reauth(db: Session, user_id: int) -> None:
    account = get_account(db, user_id)
    if account is not None:
        account.needs_reauth = True
        db.commit()


def delete_account(db: Session, user_id: int) -> GmailAccount | None:
    """Elimina la cuenta del usuario y devuelve la que había (para revocar su token)."""
    account = get_account(db, user_id)
    if account is not None:
        db.expunge(account)
        db.execute(delete(GmailAccount).where(GmailAccount.user_id == user_id))
        db.commit()
    return account
