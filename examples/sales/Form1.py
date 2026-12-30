"""Sales in a DataTable, worked on with pandas: some rows changed, and all of them summed up in
a second DataTable. README.md walks through it."""

from readymade import Form

ROWS = [
    ["2026-10-01", "Roof rack", "Car", 189.00, 2],
    ["2026-10-01", "Life jacket", "Boat", 43.85, 6],
    ["2026-10-02", "Floor mats", "Car", 34.50, 4],
    ["2026-10-03", "Bike lock", "Bike", 27.95, 3],
    ["2026-10-05", "Anchor", "Boat", 78.00, 1],
    ["2026-10-06", "Phone mount", "Car", 19.99, 5],
    ["2026-10-06", "Helmet", "Bike", 64.00, 2],
]


class Form1(Form):
    def Form_load(self):
        self.Sales.columns["Total"].formula = lambda row: row["Price"] * row["Qty"]
        self.Sales.rows = ROWS
        self.Category.list_index = 0
        self.summarize()

    def summarize(self):
        """Each category's sales, added up by pandas, in the table at the bottom."""
        df = self.Sales.to_pandas()
        totals = df.groupby("Category", observed=True)[["Qty", "Total"]].sum()
        totals["Share"] = totals["Total"] / totals["Total"].sum()  # (0.527, shown as 52.7%)
        self.Summary.from_pandas(totals, columns="keep")  # (keep: the columns drawn on the form)

    def Discount_click(self):
        """10% off one category's prices: only its rows change."""
        df = self.Sales.to_pandas()
        chosen = df.loc[df["Category"] == self.Category.text].copy()
        chosen["Price"] = 0.9 * chosen["Price"]
        self.Sales.update_pandas(chosen)
        self.summarize()
        self.Status.text = f"10% off {len(chosen)} {self.Category.text} rows"

    # ----- the table's events -----

    def Sales_cellchange(self, row, column):
        self.summarize()

    def Sales_rowdelete(self, row, values):
        self.summarize()

    def Sales_cellrefused(self, row, column, value, reason):  # typed what can't be its kind
        self.Status.text = reason


if __name__ == "__main__":
    Form1.run()
