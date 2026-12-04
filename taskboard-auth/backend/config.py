from pathlib import Path # Define o caminho do arquivo .env

from typing import Literal # Restringe um campo a uma lista de valores permitidos

from pydantic import field_validator # Permite criar regras de valiação personalizadas por campo

"""BaseSettings: classe que lê variáveis de ambiente/.env e valida os tipos
SettingsConfigDict: configura COMO a classe lê essas variáveis"""
from pydantic_settings import BaseSettings, SettingsConfigDict # Permite criar classes de configuração para o projeto

"""Pasta onde este arquivo (config.py) está.
 Garante que o .env seja achado mesmo se você rodar o servidor de outra pasta."""
BASE_DIR = Path(__file__).resolve().parent 

class Settings(BaseSettings):
    #Define onde ler as coinfigurações
    model_config=SettingsConfigDict(
        env_file=BASE_DIR/'.env', # Caminho do arquivo .env
        extra="ignore", #ignora variáveis do .env que não fora, declaradas aqui.
    )

    # Modo de execução. Só aceita "development" ou "production".
    # Um erro de digitação (ex.: "prodution") é rejeitado na hora, em vez de passar batido.
    # Controla: cookies Secure, HSTS, visibilidade do Swagger.
    ENV: Literal["development", "production"] = "development"

    # Chave secreta para assinar os JWT.
    # Sem valor padrão de propósito: se fatar no .env, a aplicação não inicia.
    SECRET_KEY: str

    #String de conexão do banco. SQLite cria o arquivo taskboard.db na pasta atual.
    #em produção seria algo como postgresql://usuario:senha@host/banco
    DATABASE_URL: str = "sqlite+aiosqlite:///./taskboard.db"

    #Endereço  do frontend React (Vite) Será usado como CORS,
    #para que só o frontend consiga acessar a API pelo navegador.
    FRONTEND_URL: str = "http://localhost:5173"

    #Hostes que a API aceita no cabeçãlho Host. (TrustedHostMiddleware)
    #No .env vem como texto JSON; o Pydantic converte para lista automaticamente.
    ALLOWED_HOSTS: list[str] = ["localhost", "127.0.0.1"]

    #validade do acess token (JWT curto), em minutos.
    ACCESS_TOKEN_MINUTES: int = 15

    #validade do refresh token (opaco longo), em dias.
    REFRESH_TOKEN_DAYS: int = 7

    # Regra executada sobre o campo SECRET_KEY ao carregar as configurações.
    @field_validator("SECRET_KEY")
    @classmethod
    def validar_secret_key(cls, valor:str) -> str:
        # Política fail-fast: chave curta é fraca, entao a aplicação nem inicia
        if len(valor) < 32:
            raise ValueError("A chave secreta deve ter no mínimo 32 caracteres(política fail-fast)")
        return valor

    #Atalho para saber se estamos em produção
    #Evita repetir 'ENV == "production"' espalhado pelo código.
    @property
    def is_production(self) -> bool:
        return self.ENV == "production"

#Instancia única, criada ao importar o módulo.
#A validação roda aqui. se algo estiver errado o erro aparece logo na partida
#Os outros arquivos usam: from config import settings
settings = Settings()