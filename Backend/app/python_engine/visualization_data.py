"""Visualization Data Module.

Prepares chart-ready data structures for frontend visualization.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from app.python_engine.dataframe_manager import DataFrameWrapper
from app.python_engine.types import (
    ChartType,
    ChartData,
)


class VisualizationData:
    """Transforms analysis results into chart-ready data structures."""

    def __init__(self, df: DataFrameWrapper) -> None:
        self.df = df

    # ------------------------------------------------------------------ #
    # Chart Data Generators
    # ------------------------------------------------------------------ #

    def line_chart(
        self,
        x_column: str,
        y_columns: list[str],
        title: str = "",
        aggregate: str = "mean",
    ) -> ChartData:
        """Prepare data for line chart."""
        # Group by x and aggregate y
        if self.df.engine == "pandas":
            grouped = self.df.native.groupby(x_column)[y_columns].agg(aggregate).reset_index()
            data = grouped.to_dict(orient="records")
        else:
            import polars as pl
            agg_exprs = [pl.col(c).mean().alias(c) if aggregate == "mean" else pl.col(c).sum().alias(c) for c in y_columns]
            grouped = self.df.native.group_by(x_column).agg(agg_exprs).sort(x_column)
            data = grouped.to_dicts()

        return ChartData(
            chart_type=ChartType.LINE,
            title=title or f"{', '.join(y_columns)} over {x_column}",
            x_column=x_column,
            y_columns=y_columns,
            data=data,
            layout={
                "xaxis": {"title": x_column},
                "yaxis": {"title": "Value"},
            },
        )

    def bar_chart(
        self,
        x_column: str,
        y_column: str,
        title: str = "",
        top_n: int = 20,
        sort: bool = True,
    ) -> ChartData:
        """Prepare data for bar chart."""
        if self.df.engine == "pandas":
            df = self.df.native.groupby(x_column)[y_column].mean().reset_index()
            if sort:
                df = df.sort_values(y_column, ascending=False)
            if top_n:
                df = df.head(top_n)
            data = df.to_dict(orient="records")
        else:
            import polars as pl
            df = self.df.native.group_by(x_column).agg(pl.col(y_column).mean()).sort(y_column, descending=sort)
            if top_n:
                df = df.head(top_n)
            data = df.to_dicts()

        return ChartData(
            chart_type=ChartType.BAR,
            title=title or f"{y_column} by {x_column}",
            x_column=x_column,
            y_columns=[y_column],
            data=data,
            layout={
                "xaxis": {"title": x_column},
                "yaxis": {"title": y_column},
            },
        )

    def scatter_plot(
        self,
        x_column: str,
        y_column: str,
        color_column: str | None = None,
        size_column: str | None = None,
        title: str = "",
        sample_size: int = 5000,
    ) -> ChartData:
        """Prepare data for scatter plot."""
        # Sample if too large
        df = self.df
        if self.df.shape[0] > sample_size:
            if self.df.engine == "pandas":
                df = DataFrameWrapper(self.df.native.sample(n=sample_size, random_state=42), "pandas")
            else:
                import polars as pl
                df = DataFrameWrapper(self.df.native.sample(n=sample_size, seed=42), "polars")

        cols = [x_column, y_column]
        if color_column:
            cols.append(color_column)
        if size_column:
            cols.append(size_column)

        if df.engine == "pandas":
            data = df.native[cols].to_dict(orient="records")
        else:
            data = df.native.select(cols).to_dicts()

        return ChartData(
            chart_type=ChartType.SCATTER,
            title=title or f"{y_column} vs {x_column}",
            x_column=x_column,
            y_columns=[y_column],
            data=data,
            layout={
                "xaxis": {"title": x_column},
                "yaxis": {"title": y_column},
            },
        )

    def heatmap(
        self,
        columns: list[str] | None = None,
        method: str = "correlation",
        title: str = "",
    ) -> ChartData:
        """Prepare data for heatmap (correlation matrix, etc.)."""
        numeric_cols = columns or [c for c in self.df.columns if self._is_numeric(c)]

        if self.df.engine == "pandas":
            if method == "correlation":
                matrix = self.df.native[numeric_cols].corr()
            elif method == "covariance":
                matrix = self.df.native[numeric_cols].cov()
            else:
                raise ValueError(f"Unknown heatmap method: {method}")

            # Convert to long format
            data = []
            for i, row in matrix.iterrows():
                for col, val in row.items():
                    data.append({"x": col, "y": i, "value": float(val)})
        else:
            import polars as pl
            mat = self.df.native.select(numeric_cols).corr()
            data = []
            for row in mat.iter_rows(named=True):
                for col, val in row.items():
                    data.append({"x": col, "y": row[numeric_cols[0]], "value": float(val)})

        return ChartData(
            chart_type=ChartType.HEATMAP,
            title=title or f"{method.capitalize()} Heatmap",
            x_column="x",
            y_columns=["y", "value"],
            data=data,
            layout={
                "xaxis": {"title": "Features"},
                "yaxis": {"title": "Features"},
            },
        )

    def histogram(
        self,
        column: str,
        bins: int = 30,
        title: str = "",
    ) -> ChartData:
        """Prepare data for histogram."""
        if self.df.engine == "pandas":
            hist, edges = np.histogram(self.df.native[column].dropna(), bins=bins)
            centers = (edges[:-1] + edges[1:]) / 2
            data = [{"bin_center": float(c), "count": int(h)} for c, h in zip(centers, hist)]
        else:
            import polars as pl
            hist, edges = np.histogram(self.df.native[column].drop_null().to_numpy(), bins=bins)
            centers = (edges[:-1] + edges[1:]) / 2
            data = [{"bin_center": float(c), "count": int(h)} for c, h in zip(centers, hist)]

        return ChartData(
            chart_type=ChartType.HISTOGRAM,
            title=title or f"Distribution of {column}",
            x_column="bin_center",
            y_columns=["count"],
            data=data,
            layout={
                "xaxis": {"title": column},
                "yaxis": {"title": "Frequency"},
            },
        )

    def box_plot(
        self,
        columns: list[str],
        group_by: str | None = None,
        title: str = "",
    ) -> ChartData:
        """Prepare data for box plot."""
        if self.df.engine == "pandas":
            if group_by:
                data = self.df.native.groupby(group_by)[columns].apply(
                    lambda x: {
                        "min": float(x.min()),
                        "q1": float(x.quantile(0.25)),
                        "median": float(x.median()),
                        "q3": float(x.quantile(0.75)),
                        "max": float(x.max()),
                        "outliers": x[~((x >= x.quantile(0.25) - 1.5*(x.quantile(0.75)-x.quantile(0.25))) &
                                       (x <= x.quantile(0.75) + 1.5*(x.quantile(0.75)-x.quantile(0.25))))].tolist(),
                    }
                ).to_dict()
            else:
                data = {}
                for col in columns:
                    s = self.df.native[col].dropna()
                    data[col] = {
                        "min": float(s.min()),
                        "q1": float(s.quantile(0.25)),
                        "median": float(s.median()),
                        "q3": float(s.quantile(0.75)),
                        "max": float(s.max()),
                        "outliers": s[~((s >= s.quantile(0.25) - 1.5*(s.quantile(0.75)-s.quantile(0.25))) &
                                       (s <= s.quantile(0.75) + 1.5*(s.quantile(0.75)-s.quantile(0.25))))].tolist(),
                    }
        else:
            import polars as pl
            data = {}
            for col in columns:
                s = self.df.native[col].drop_nulls()
                q1 = s.quantile(0.25)
                q3 = s.quantile(0.75)
                iqr = q3 - q1
                data[col] = {
                    "min": float(s.min()),
                    "q1": float(q1),
                    "median": float(s.median()),
                    "q3": float(q3),
                    "max": float(s.max()),
                    "outliers": s.filter((s < q1 - 1.5*iqr) | (s > q3 + 1.5*iqr)).to_list(),
                }

        return ChartData(
            chart_type=ChartType.BOX,
            title=title or "Box Plot",
            x_column=group_by or "variable",
            y_columns=columns,
            data=[data] if not group_by else data,
            layout={
                "xaxis": {"title": group_by or "Variable"},
                "yaxis": {"title": "Value"},
            },
        )

    def violin_plot(
        self,
        column: str,
        group_by: str | None = None,
        title: str = "",
    ) -> ChartData:
        """Prepare data for violin plot (returns data for KDE)."""
        if self.df.engine == "pandas":
            if group_by:
                groups = self.df.native.groupby(group_by)[column].apply(lambda x: x.dropna().tolist()).to_dict()
            else:
                groups = {"all": self.df.native[column].dropna().tolist()}
        else:
            import polars as pl
            if group_by:
                groups = self.df.native.group_by(group_by).agg(pl.col(column).drop_nulls().alias("vals")).to_dict(as_series=False)
                groups = dict(zip(groups[group_by], groups["vals"]))
            else:
                groups = {"all": self.df.native[column].drop_nulls().to_list()}

        return ChartData(
            chart_type=ChartType.VIOLIN,
            title=title or f"Violin Plot of {column}",
            x_column=group_by or "all",
            y_columns=[column],
            data=[{"group": k, "values": v} for k, v in groups.items()],
            layout={
                "xaxis": {"title": group_by or "Group"},
                "yaxis": {"title": column},
            },
        )

    def time_series(
        self,
        time_column: str,
        value_columns: list[str],
        title: str = "",
        resample: str | None = None,
    ) -> ChartData:
        """Prepare data for time series chart."""
        if self.df.engine == "pandas":
            df = self.df.native.copy()
            df[time_column] = pd.to_datetime(df[time_column])
            df = df.set_index(time_column).sort_index()
            if resample:
                df = df[value_columns].resample(resample).mean()
            data = df.reset_index().to_dict(orient="records")
        else:
            import polars as pl
            df = self.df.native.select([time_column] + value_columns).sort(time_column)
            if resample:
                # Polars resample not directly available
                pass
            data = df.to_dicts()

        return ChartData(
            chart_type=ChartType.LINE,
            title=title or f"{', '.join(value_columns)} over Time",
            x_column=time_column,
            y_columns=value_columns,
            data=data,
            layout={
                "xaxis": {"title": "Time", "type": "date"},
                "yaxis": {"title": "Value"},
            },
        )

    def waterfall(
        self,
        categories: list[str],
        values: list[float],
        title: str = "",
    ) -> ChartData:
        """Prepare data for waterfall chart."""
        running = 0
        data = []
        for cat, val in zip(categories, values):
            running += val
            data.append({
                "category": cat,
                "value": float(val),
                "running_total": float(running),
            })

        return ChartData(
            chart_type=ChartType.WATERFALL,
            title=title or "Waterfall Chart",
            x_column="category",
            y_columns=["value", "running_total"],
            data=data,
            layout={
                "xaxis": {"title": "Category"},
                "yaxis": {"title": "Value"},
            },
        )

    def geographic(
        self,
        lat_column: str,
        lon_column: str,
        value_column: str | None = None,
        title: str = "",
    ) -> ChartData:
        """Prepare data for geographic map."""
        if self.df.engine == "pandas":
            data = self.df.native[[lat_column, lon_column]].dropna().to_dict(orient="records")
            if value_column:
                data = [{**d, "value": float(self.df.native.loc[i, value_column])}
                        for i, d in enumerate(data) if i < len(self.df.native)]
        else:
            import polars as pl
            data = self.df.native.select([lat_column, lon_column]).drop_nulls().to_dicts()
            if value_column:
                vals = self.df.native.select(value_column).to_list()
                data = [{**d, "value": float(vals[i])} for i, d in enumerate(data)]

        return ChartData(
            chart_type=ChartType.GEO,
            title=title or "Geographic Distribution",
            x_column=lon_column,
            y_columns=[lat_column, value_column] if value_column else [lat_column],
            data=data,
            layout={
                "geo": {"scope": "world", "projection": {"type": "natural earth"}},
            },
        )

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #

    def _is_numeric(self, column: str) -> bool:
        dtype = self.df.dtypes.get(column, "")
        return any(t in dtype.lower() for t in ["int", "float", "numeric", "double"])