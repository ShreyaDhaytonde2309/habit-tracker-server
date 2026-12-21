from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.migrations import add_missing_habit_columns
from app.models.habit import Habit


def make_engine():
    return create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )


def create_old_habits_table(engine):
    with engine.begin() as connection:
        connection.execute(
            text(
                "CREATE TABLE habits ("
                "id INTEGER PRIMARY KEY, name VARCHAR(200) NOT NULL, "
                "category VARCHAR(50) NOT NULL DEFAULT 'General', "
                "target_per_week INTEGER NOT NULL DEFAULT 7, "
                "notes VARCHAR(1000), archived BOOLEAN NOT NULL DEFAULT '0')"
            )
        )
        connection.execute(text("INSERT INTO habits (name) VALUES ('Existing habit')"))


def column_names(engine):
    return {column["name"] for column in inspect(engine).get_columns("habits")}


def test_adds_priority_and_pinned_to_an_existing_table():
    engine = make_engine()
    create_old_habits_table(engine)

    add_missing_habit_columns(engine)

    assert {"priority", "pinned"} <= column_names(engine)


def test_existing_rows_get_the_default_values():
    engine = make_engine()
    create_old_habits_table(engine)

    add_missing_habit_columns(engine)

    with engine.connect() as connection:
        row = connection.execute(text("SELECT priority, pinned FROM habits")).one()
    assert row.priority == "Medium"
    assert not row.pinned


def test_upgraded_table_works_with_the_models():
    engine = make_engine()
    create_old_habits_table(engine)
    add_missing_habit_columns(engine)

    session = sessionmaker(bind=engine)()
    habit = session.query(Habit).one()

    assert habit.priority == "Medium"
    assert habit.pinned is False


def test_running_twice_changes_nothing():
    engine = make_engine()
    create_old_habits_table(engine)

    add_missing_habit_columns(engine)
    add_missing_habit_columns(engine)

    assert {"priority", "pinned"} <= column_names(engine)


def test_a_fresh_database_already_has_the_columns():
    engine = make_engine()
    Base.metadata.create_all(bind=engine)
    before = column_names(engine)

    add_missing_habit_columns(engine)

    assert column_names(engine) == before
    assert {"priority", "pinned"} <= before
