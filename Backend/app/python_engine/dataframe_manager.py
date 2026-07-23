"""DataFrame Manager - abstraction layer for Pandas and Polars.

Provides a unified interface so the engine can switch between
Pandas and Polars without changing analysis code.
"""

from __future__ import annotations

from typing import Any, Literal

EngineType = Literal["pandas", "polars"]


class DataFrameWrapper:
    """Unified wrapper around pandas.DataFrame or polars.DataFrame."""

    def __init__(self, df: Any, engine: EngineType = "pandas") -> None:
        self._df = df
        self._engine = engine

    @property
    def engine(self) -> EngineType:
        return self._engine

    @property
    def native(self) -> Any:
        return self._df

    # ------------------------------------------------------------------ #
    # Core properties
    # ------------------------------------------------------------------ #

    @property
    def shape(self) -> tuple[int, int]:
        return self._df.shape

    @property
    def columns(self) -> list[str]:
        if self._engine == "pandas":
            return list(self._df.columns)
        return list(self._df.columns)

    @property
    def dtypes(self) -> dict[str, str]:
        if self._engine == "pandas":
            return {c: str(t) for c, t in self._df.dtypes.items()}
        return {c: str(t) for c, t in zip(self._df.columns, self._df.dtypes)}

    @property
    def memory_usage(self) -> int:
        if self._engine == "pandas":
            return int(self._df.memory_usage(deep=True).sum())
        # Polars
        return sum(self._df.get_column(c).estimated_size() for c in self._df.columns)

    # ------------------------------------------------------------------ #
    # Indexing / Selection
    # ------------------------------------------------------------------ #

    def __getitem__(self, key: Any) -> "DataFrameWrapper":
        if self._engine == "pandas":
            return DataFrameWrapper(self._df[key], "pandas")
        return DataFrameWrapper(self._df[key], "polars")

    def select(self, columns: list[str]) -> "DataFrameWrapper":
        if self._engine == "pandas":
            return DataFrameWrapper(self._df[columns], "pandas")
        return DataFrameWrapper(self._df.select(columns), "polars")

    def drop(self, columns: list[str], axis: int = 1) -> "DataFrameWrapper":
        if self._engine == "pandas":
            return DataFrameWrapper(self._df.drop(columns, axis=axis), "pandas")
        return DataFrameWrapper(self._df.drop(columns), "polars")

    def rename(self, mapping: dict[str, str]) -> "DataFrameWrapper":
        if self._engine == "pandas":
            return DataFrameWrapper(self._df.rename(columns=mapping), "pandas")
        return DataFrameWrapper(self._df.rename(mapping), "polars")

    def filter(self, condition: Any) -> "DataFrameWrapper":
        if self._engine == "pandas":
            return DataFrameWrapper(self._df[condition], "pandas")
        return DataFrameWrapper(self._df.filter(condition), "polars")

    def head(self, n: int = 5) -> "DataFrameWrapper":
        if self._engine == "pandas":
            return DataFrameWrapper(self._df.head(n), "pandas")
        return DataFrameWrapper(self._df.head(n), "polars")

    def tail(self, n: int = 5) -> "DataFrameWrapper":
        if self._engine == "pandas":
            return DataFrameWrapper(self._df.tail(n), "pandas")
        return DataFrameWrapper(self._df.tail(n), "polars")

    # ------------------------------------------------------------------ #
    # Transformations
    # ------------------------------------------------------------------ #

    def fillna(self, value: Any, subset: list[str] | None = None) -> "DataFrameWrapper":
        if self._engine == "pandas":
            df = self._df.copy()
            if subset:
                df[subset] = df[subset].fillna(value)
            else:
                df = df.fillna(value)
            return DataFrameWrapper(df, "pandas")
        # Polars
        import polars as pl
        if subset:
            return DataFrameWrapper(self._df.with_columns([
                pl.col(c).fill_null(value) for c in subset
            ]), "polars")
        return DataFrameWrapper(self._df.fill_null(value), "polars")

    def dropna(self, subset: list[str] | None = None, how: str = "any") -> "DataFrameWrapper":
        if self._engine == "pandas":
            return DataFrameWrapper(self._df.dropna(subset=subset, how=how), "pandas")
        return DataFrameWrapper(self._df.drop_nulls(subset=subset), "polars")

    def drop_duplicates(self, subset: list[str] | None = None, keep: str = "first") -> "DataFrameWrapper":
        if self._engine == "pandas":
            return DataFrameWrapper(self._df.drop_duplicates(subset=subset, keep=keep), "pandas")
        return DataFrameWrapper(self._df.unique(subset=subset, keep=keep), "polars")

    def astype(self, mapping: dict[str, Any]) -> "DataFrameWrapper":
        if self._engine == "pandas":
            return DataFrameWrapper(self._df.astype(mapping), "pandas")
        import polars as pl
        pl_types = {
            "int": pl.Int64,
            "float": pl.Float64,
            "str": pl.Utf8,
            "bool": pl.Boolean,
            "datetime": pl.Datetime,
            "date": pl.Date,
        }
        exprs = [pl.col(k).cast(pl_types.get(v, v)) for k, v in mapping.items()]
        return DataFrameWrapper(self._df.with_columns(exprs), "polars")

    def assign(self, **kwargs: Any) -> "DataFrameWrapper":
        if self._engine == "pandas":
            return DataFrameWrapper(self._df.assign(**kwargs), "pandas")
        return DataFrameWrapper(self._df.with_columns(**kwargs), "polars")

    def apply(self, func: Any, axis: int = 0) -> Any:
        if self._engine == "pandas":
            return self._df.apply(func, axis=axis)
        return self._df.select(pl.all().map_elements(func)).to_series()

    # ------------------------------------------------------------------ #
    # GroupBy / Aggregation
    # ------------------------------------------------------------------ #

    def groupby(self, by: str | list[str]) -> "GroupByWrapper":
        if self._engine == "pandas":
            return GroupByWrapper(self._df.groupby(by), "pandas")
        return GroupByWrapper(self._df.group_by(by), "polars")

    def agg(self, mapping: dict[str, str | list[str]]) -> "DataFrameWrapper":
        if self._engine == "pandas":
            return DataFrameWrapper(self._df.agg(mapping), "pandas")
        import polars as pl
        agg_exprs = []
        for col, funcs in mapping.items():
            if isinstance(funcs, str):
                funcs = [funcs]
            for f in funcs:
                agg_exprs.append(getattr(pl.col(col), f)().alias(f"{col}_{f}"))
        return DataFrameWrapper(self._df.select(agg_exprs), "polars")

    # ------------------------------------------------------------------ #
    # Statistics
    # ------------------------------------------------------------------ #

    def describe(self, include: str = "all") -> "DataFrameWrapper":
        if self._engine == "pandas":
            return DataFrameWrapper(self._df.describe(include=include), "pandas")
        return DataFrameWrapper(self._df.describe(), "polars")

    def corr(self, method: str = "pearson") -> "DataFrameWrapper":
        if self._engine == "pandas":
            return DataFrameWrapper(self._df.corr(method=method), "pandas")
        import polars as pl
        numeric = self._df.select(pl.col(pl.NUMERIC_DTYPES))
        return DataFrameWrapper(numeric.corr(method=method), "polars")

    def cov(self) -> "DataFrameWrapper":
        if self._engine == "pandas":
            return DataFrameWrapper(self._df.cov(), "pandas")
        import polars as pl
        numeric = self._df.select(pl.col(pl.NUMERIC_DTYPES))
        return DataFrameWrapper(numeric.cov(), "polars")

    # ------------------------------------------------------------------ #
    # Time Series
    # ------------------------------------------------------------------ #

    def rolling(self, window: int, min_periods: int = 1) -> "RollingWrapper":
        return RollingWrapper(self._df.rolling(window, min_periods=min_periods), self._engine)

    def shift(self, periods: int = 1) -> "DataFrameWrapper":
        if self._engine == "pandas":
            return DataFrameWrapper(self._df.shift(periods), "pandas")
        return DataFrameWrapper(self._df.shift(periods), "polars")

    def pct_change(self, periods: int = 1) -> "DataFrameWrapper":
        if self._engine == "pandas":
            return DataFrameWrapper(self._df.pct_change(periods), "pandas")
        return DataFrameWrapper(self._df.pct_change(periods), "polars")

    # ------------------------------------------------------------------ #
    # Conversion
    # ------------------------------------------------------------------ #

    def to_pandas(self) -> Any:
        if self._engine == "pandas":
            return self._df
        return self._df.to_pandas()

    def to_polars(self) -> Any:
        if self._engine == "polars":
            return self._df
        import polars as pl
        return pl.from_pandas(self._df)

    def to_dict(self, orient: str = "records") -> Any:
        if self._engine == "pandas":
            return self._df.to_dict(orient)
        return self._df.to_dicts()

    def to_numpy(self) -> Any:
        if self._engine == "pandas":
            return self._df.to_numpy()
        return self._df.to_numpy()


class GroupByWrapper:
    """Wrapper around pandas/polars GroupBy."""

    def __init__(self, grouped: Any, engine: str) -> None:
        self._grouped = grouped
        self._engine = engine

    def agg(self, mapping: dict[str, str | list[str]]) -> DataFrameWrapper:
        if self._engine == "pandas":
            return DataFrameWrapper(self._grouped.agg(mapping), "pandas")
        import polars as pl
        agg_exprs = []
        for col, funcs in mapping.items():
            if isinstance(funcs, str):
                funcs = [funcs]
            for f in funcs:
                agg_exprs.append(getattr(pl.col(col), f)().alias(f"{col}_{f}"))
        return DataFrameWrapper(self._grouped.agg(agg_exprs), "polars")

    def mean(self) -> DataFrameWrapper:
        if self._engine == "pandas":
            return DataFrameWrapper(self._grouped.mean(), "pandas")
        return DataFrameWrapper(self._grouped.mean(), "polars")

    def sum(self) -> DataFrameWrapper:
        if self._engine == "pandas":
            return DataFrameWrapper(self._grouped.sum(), "pandas")
        return DataFrameWrapper(self._grouped.sum(), "polars")

    def std(self) -> DataFrameWrapper:
        if self._engine == "pandas":
            return DataFrameWrapper(self._grouped.std(), "pandas")
        return DataFrameWrapper(self._grouped.std(), "polars")

    def count(self) -> DataFrameWrapper:
        if self._engine == "pandas":
            return DataFrameWrapper(self._grouped.count(), "pandas")
        return DataFrameWrapper(self._grouped.count(), "polars")

    def apply(self, func: Any) -> DataFrameWrapper:
        if self._engine == "pandas":
            return DataFrameWrapper(self._grouped.apply(func), "pandas")
        return DataFrameWrapper(self._grouped.map_groups(func), "polars")


class RollingWrapper:
    """Wrapper around pandas/polars Rolling."""

    def __init__(self, rolling: Any, engine: str) -> None:
        self._rolling = rolling
        self._engine = engine

    def mean(self) -> DataFrameWrapper:
        if self._engine == "pandas":
            return DataFrameWrapper(self._rolling.mean(), "pandas")
        return DataFrameWrapper(self._rolling.mean(), "polars")

    def std(self) -> DataFrameWrapper:
        if self._engine == "pandas":
            return DataFrameWrapper(self._rolling.std(), "pandas")
        return DataFrameWrapper(self._rolling.std(), "polars")

    def sum(self) -> DataFrameWrapper:
        if self._engine == "pandas":
            return DataFrameWrapper(self._rolling.sum(), "pandas")
        return DataFrameWrapper(self._rolling.sum(), "polars")

    def min(self) -> DataFrameWrapper:
        if self._engine == "pandas":
            return DataFrameWrapper(self._rolling.min(), "pandas")
        return DataFrameWrapper(self._rolling.min(), "polars")

    def max(self) -> DataFrameWrapper:
        if self._engine == "pandas":
            return DataFrameWrapper(self._rolling.max(), "pandas")
        return DataFrameWrapper(self._rolling.max(), "polars")

    def apply(self, func: Any) -> DataFrameWrapper:
        if self._engine == "pandas":
            return DataFrameWrapper(self._rolling.apply(func), "pandas")
        return DataFrameWrapper(self._rolling.map(func), "polars")


# -------------------------------------------------------------------------- #
# Factory
# -------------------------------------------------------------------------- #


def load_dataframe(
    source: Any,
    engine: str = "pandas",
    **kwargs: Any,
) -> DataFrameWrapper:
    """Load a DataFrame from various sources."""
    if engine == "pandas":
        import pandas as pd
        if isinstance(source, str):
            if source.endswith(".csv"):
                df = pd.read_csv(source, **kwargs)
            elif source.endswith((".parquet", ".pq")):
                df = pd.read_parquet(source, **kwargs)
            elif source.endswith(".json"):
                df = pd.read_json(source, **kwargs)
            else:
                raise ValueError(f"Unsupported file format: {source}")
        elif isinstance(source, list):
            df = pd.DataFrame(source)
        elif isinstance(source, dict):
            df = pd.DataFrame(source)
        else:
            df = source
        return DataFrameWrapper(df, "pandas")
    else:
        import polars as pl
        if isinstance(source, str):
            if source.endswith(".csv"):
                df = pl.read_csv(source, **kwargs)
            elif source.endswith((".parquet", ".pq")):
                df = pl.read_parquet(source, **kwargs)
            elif source.endswith(".json"):
                df = pl.read_json(source, **kwargs)
            else:
                raise ValueError(f"Unsupported file format: {source}")
        elif isinstance(source, list):
            df = pl.DataFrame(source)
        elif isinstance(source, dict):
            df = pl.DataFrame(source)
        else:
            df = source
        return DataFrameWrapper(df, "polars")