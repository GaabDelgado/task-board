# AsyncGenerator: tipo de uma função async que usa yield
from collections.abc import AsyncGenerator

# event: executa um comando toda vez que uma conexão é aberta
from sqlalchemy import event

# create_async_engine: a "linha telefônica" até o banco, versão assíncrona
# async_sessionmaker: fábrica de sessões (as "ligações")
# AsyncSession: o tipo da sessão
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# DeclarativeBase: molde de onde todos os models herdam
from sqlalchemy.orm import DeclarativeBase

from config import settings

# Engine assíncrona. Criada UMA vez para a aplicação inteira.
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,  # True mostra o SQL no terminal (útil só para estudar)
)

# O SQLite ignora chaves estrangeiras por padrão.
# Sem isto, o ON DELETE CASCADE do seu PDF não funciona.
# O evento é registrado em engine.sync_engine (o motor síncrono interno).
if settings.DATABASE_URL.startswith("sqlite"):

    @event.listens_for(engine.sync_engine, "connect")
    def ativar_chaves_estrangeiras(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


# Fábrica de sessões assíncronas
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    autoflush=False,         # você decide quando enviar mudanças ao banco
    expire_on_commit=False,  # essencial no modo async: evita o erro MissingGreenlet
)


# Molde de onde todos os models herdam
class Base(DeclarativeBase):
    pass


# Dependência do FastAPI: uma sessão por requisição, fechada automaticamente
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as db:
        yield db