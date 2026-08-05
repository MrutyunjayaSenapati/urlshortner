import uvicorn
from alembic import config as alembic_config


def dev() -> None:
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)


def migrate() -> None:
    alembic_config.main(argv=["upgrade", "head"])
