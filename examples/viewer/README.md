# An SQLite viewer

Opens any SQLite database, lists its tables, and shows the one you choose. Open it in the IDE:

    readymade examples/viewer

and press **F5**. Click **Open...** and choose a database (examples/sqlite makes one,
inventory.db, when it runs), then choose a table. A click on a header sorts.

## How

```python
self.Tables.items = sql_tables(path)

self.Rows.dbfile = path
self.Rows.dbtable = "items"
self.Rows.load_sql()
```

- `sql_tables(path)` names the database's tables, then its views.
- `dbfile` and `dbtable` say where the rows are. Setting them loads nothing: `load_sql()` does,
  and makes the columns from the table's own. In one line, that's
  `load_sql(dbfile=path, dbtable="items")`.
- The DataTable's **dbmode** is `readonly` (in the Properties panel), so the database is
  opened only for reading, and the cells can't be edited.

## Try

Show only some of the rows, with a query:

```python
self.Rows.load_sql(dbtable=None, query='SELECT * FROM items WHERE "In stock" < ?', params=(5,))
```

To make it an editor, choose `editable` as the dbmode and add a Save button that calls
`self.Rows.save_sql()`. examples/sqlite shows what else saving may need: a rule broken, or
someone else's change.
