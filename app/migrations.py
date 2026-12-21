from sqlalchemy import Engine, inspect, text

NEW_HABIT_COLUMNS = {
    "priority": "VARCHAR(10) NOT NULL DEFAULT 'Medium'",
    "pinned": "BOOLEAN NOT NULL DEFAULT '0'",
}


def add_missing_habit_columns(engine: Engine) -> None:
    existing = {column["name"] for column in inspect(engine).get_columns("habits")}
    with engine.begin() as connection:
        for name, definition in NEW_HABIT_COLUMNS.items():
            if name not in existing:
                connection.execute(text(f"ALTER TABLE habits ADD COLUMN {name} {definition}"))
