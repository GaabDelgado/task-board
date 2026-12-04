from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, String
#Mapped/mapped_column: forma moderna(SQLAlchemy 2.0) declarar colunas com tipo
#Validates: executa uma função toda vez que um campo é atribuido
from sqlalchemy.orm import Mapped, mapped_column, validates
#TypeDecorator: permite criar um tipo de coluna parsonalizado
from sqlalchemy.types import TypeDecorator

from database import Base

def agora_utc() -> datetime:
    """Data/hora atual em UTC. com fuso. Padrão único para todo o projeto"""
    return datetime.now(timezone.utc)

class UTCDateTime(TypeDecorator):
    """O SQLite não guarda fuso horário: devolve datas 'ingênuas' (sem tzinfo).
    Comparar uma data ingênua com uma nova com fuso causa TypeError.
    Este tipo garante que toda data entra e sai do banco em UTC com fuso"""

    impl = DateTime(timezone=True)  # tipo subjacente com fuso
    cache_ok = True  # otimização: o SQLAlchemy não precisa recriar o tipo toda hora

    def process_bind_param(self, value: datetime | None, dialect) -> datetime | None:
        """Antes de gravar no banco, converte para UTC com fuso"""
        if value is not None:
            if value.tzinfo is None:
                raise ValueError("datetime precisa ter fuso horário (use UTC)")
            value = value.astimezone(timezone.utc)
        return value

    def process_result_value(self, value, dialect):
    #Ao lerse vier sem fuso (Caso do SQLite) marca como UTC
        if value is not None and value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] =mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(String(100))

    #unique + index: o banco GARANTE que não existem dois e-mails iguais, e a busca por email (login) fica rápida
    email: Mapped[str] = mapped_column(String(255),unique=True, index=True)

    #Só o hash Argon2id é guardado, nunca a senha,255 sobra parao hash (~100 chars)
    password: Mapped[str] = mapped_column(String(255))

    #Permite bloquear uma conta na hora, sem apagar o usuário do banco
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=agora_utc)

    @validates("email")
    def normalizar_email(self, key, valor:str) -> str:
        """Normaliza o email para minúsculas e sem espaços"""
        return valor.strip().lower()

class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)

    """ondelete="CASCADE": apagar o usuário apaga seus tokens(EXIGE O PRAGMA DO SQLITE)
    que já foiativada no database.py
    index=True: "logout-all" busca todos os tokens de um usuário"""
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )

    """UUID (texto de 36 caracteres) da cadeia de login. Cada login cria uma família nova;
    cada rotação mantém a mesma. Gerado no login (security/main), por isso sem default aqui.
    index=True: ao detectar reuso, busca-se a família inteira para revogar"""
    family_id: Mapped[str] = mapped_column(String(36), index=True)

    #SHA-256 em hexadecimal  = sempre 64 caracteres
    #unique + index: é a coluna usada ára localizar o token recebido
    token_hash: Mapped[str] = mapped_column(String(64),unique=True, index=True)

    expires_at: Mapped[datetime]= mapped_column(UTCDateTime)

    #Marcado como True na rotação ou logout. Um novo token já revogado que reaparece = reuso
    revoked: Mapped[bool]= mapped_column(Boolean, default=False)

    created_at: Mapped[datetime]= mapped_column(UTCDateTime, default=agora_utc)

    