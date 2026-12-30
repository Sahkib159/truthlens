from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_initial_migration_upgrades_and_downgrades_clean_sqlite(tmp_path):
    database = tmp_path / "migration-test.db"
    config = Config("alembic.ini")
    config.set_main_option("sqlalchemy.url", f"sqlite:///{database}")

    command.upgrade(config, "head")
    engine = create_engine(f"sqlite:///{database}")
    inspector = inspect(engine)
    assert "stored_reports" in inspector.get_table_names()
    assert "stored_media_reports" in inspector.get_table_names()
    columns = {column["name"] for column in inspector.get_columns("stored_reports")}
    assert {"id", "access_token_hash", "created_at", "expires_at", "image_facts", "provenance"} <= columns
    engine.dispose()

    command.downgrade(config, "base")
    engine = create_engine(f"sqlite:///{database}")
    assert "stored_reports" not in inspect(engine).get_table_names()
    assert "stored_media_reports" not in inspect(engine).get_table_names()
    engine.dispose()
