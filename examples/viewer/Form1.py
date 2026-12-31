"""Opens any SQLite database, lists its tables, and shows the one chosen. README.md walks
through it."""

import sqlite3

from readymade import Form, msgbox, open_file_dialog, sql_tables

DATABASES = {"SQLite databases": "*.db *.sqlite *.sqlite3 *.db3", "All files": "*"}


class Form1(Form):
    def OpenButton_click(self):
        path = open_file_dialog("Open a database", DATABASES)
        if path:
            self.open_database(path)

    def open_database(self, path):
        try:
            tables = sql_tables(path)
        except (OSError, sqlite3.Error) as e:
            msgbox(f"Can't open {path}: {e}", icon="error")
            return
        if not tables:
            msgbox(f"{path} has no tables", icon="info")
            return
        self.Rows.dbfile = path  # (this only says where: load_sql() loads the rows)
        self.Tables.items = tables
        self.Tables.text = tables[0]
        self.show_table()

    def show_table(self):
        self.Rows.dbtable = self.Tables.text
        try:
            self.Rows.load_sql()  # (the columns come from the table)
        except (OSError, ValueError, sqlite3.Error) as e:
            msgbox(f"Can't show {self.Rows.dbtable}: {e}", icon="error")
            return
        self.text = f"{self.Rows.dbtable} - SQLite viewer"
        self.Status.text = f"{len(self.Rows.rows):,} rows in {self.Rows.dbtable}, {self.Rows.dbfile}"

    def Tables_click(self):
        self.show_table()
