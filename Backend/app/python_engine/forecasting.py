"""Forecasting Module.

Supports:
- Moving Average
- Exponential Smoothing
- ARIMA
- Trend Detection
- Seasonality Detection
- Forecast confidence intervals
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

import numpy as np
from scipy import stats
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.holtwinters import ExponentialSmoothing, SimpleExpSmoothing
from statsmodels.tsa.seasonal import seasonal_decompose
from statsmodels.tsa.stattools import adfuller

from app.python_engine.dataframe_manager import DataFrameWrapper
from app.python_engine.types import (
    ForecastMethod,
    ForecastPoint,
    ForecastResult,
)


class ForecastingEngine:
    """Time series forecasting with multiple methods."""

    def __init__(self, df: DataFrameWrapper) -> None:
        self.df = df

    def forecast(
        self,
        target: str,
        time_column: str,
        method: ForecastMethod = ForecastMethod.ARIMA,
        horizon: int = 10,
        confidence: float = 0.95,
        **kwargs: Any,
    ) -> ForecastResult:
        """Generate forecasts using specified method."""
        if target not in self.df.columns:
            raise ValueError(f"Target column '{target}' not found")
        if time_column not in self.df.columns:
            raise ValueError(f"Time column '{time_column}' not found")

        # Prepare time series
        ts_data = self._prepare_time_series(target, time_column)
        train_size = len(ts_data) - min(horizon, len(ts_data) // 4)
        test_size = len(ts_data) - train_size

        train_data = ts_data[:train_size]
        test_data = ts_data[train_size:] if test_size > 0 else None

        # Generate forecast based on method
        if method == ForecastMethod.MOVING_AVERAGE:
            forecast_vals, conf_int = self._moving_average_forecast(train_data, horizon, **kwargs)
        elif method == ForecastMethod.EXPONENTIAL_SMOOTHING:
            forecast_vals, conf_int = self._exp_smoothing_forecast(train_data, horizon, confidence, **kwargs)
        elif method == ForecastMethod.HOLT_WINTERS:
            forecast_vals, conf_int = self._holt_winters_forecast(train_data, horizon, confidence, **kwargs)
        elif method == ForecastMethod.ARIMA:
            forecast_vals, conf_int = self._arima_forecast(train_data, horizon, confidence, **kwargs)
        else:
            raise ValueError(f"Unsupported forecast method: {method}")

        # Generate timestamps for forecast
        last_time = self._get_last_timestamp(time_column)
        freq = self._infer_frequency(time_column)
        forecast_times = self._generate_timestamps(last_time, horizon, freq)

        # Build forecast points
        forecast_points = []
        for i, val in enumerate(forecast_vals):
            lower = conf_int[i][0] if conf_int else None
            upper = conf_int[i][1] if conf_int else None
            forecast_points.append(ForecastPoint(
                timestamp=forecast_times[i],
                value=float(val),
                lower_bound=float(lower) if lower is not None else None,
                upper_bound=float(upper) if upper is not None else None,
            ))

        # Metrics on test set
        metrics = {}
        if test_data is not None and len(test_data) > 0:
            test_forecast = self._forecast_in_sample(train_data, len(test_data), method, **kwargs)
            metrics = self._compute_metrics(test_data, test_forecast)

        # Trend and seasonality
        trend = self._detect_trend(ts_data)
        seasonality = self._detect_seasonality(ts_data)

        interpretation = self._generate_interpretation(forecast_vals, trend, seasonality, metrics)

        return ForecastResult(
            method=method,
            target_column=target,
            train_size=train_size,
            test_size=test_size,
            forecast=forecast_points,
            metrics=metrics,
            trend=trend,
            seasonality=seasonality,
            business_interpretation=interpretation,
        )

    # ------------------------------------------------------------------ #
    # Forecasting Methods
    # ------------------------------------------------------------------ #

    def _moving_average_forecast(
        self, data: np.ndarray, horizon: int, window: int = 7, **kwargs: Any
    ) -> tuple[np.ndarray, list[tuple[float, float]] | None]:
        """Simple moving average forecast."""
        if len(data) < window:
            window = len(data)

        ma = np.convolve(data, np.ones(window)/window, mode='valid')
        last_ma = ma[-1]

        # Forecast is constant at last MA value
        forecast = np.full(horizon, last_ma)

        # Confidence interval based on MA residuals
        residuals = data[window-1:] - ma
        resid_std = np.std(residuals) if len(residuals) > 1 else np.std(data)
        z = stats.norm.ppf(0.975)
        margin = z * resid_std
        conf_int = [(float(last_ma - margin), float(last_ma + margin)) for _ in range(horizon)]

        return forecast, conf_int

    def _exp_smoothing_forecast(
        self, data: np.ndarray, horizon: int, confidence: float = 0.95, **kwargs: Any
    ) -> tuple[np.ndarray, list[tuple[float, float]]]:
        """Simple exponential smoothing forecast."""
        model = SimpleExpSmoothing(data).fit(smoothing_level=kwargs.get('alpha', None), optimized=True)
        forecast = model.forecast(horizon)

        # Prediction intervals
        from statsmodels.tsa.api import ExponentialSmoothing as ES
        model_full = ES(data).fit()
        pred = model_full.get_prediction(len(data), len(data) + horizon - 1)
        conf_int = pred.conf_int(alpha=1-confidence)
        conf_list = [(float(row[0]), float(row[1])) for row in conf_int]

        return forecast, conf_list

    def _holt_winters_forecast(
        self, data: np.ndarray, horizon: int, confidence: float = 0.95, **kwargs: Any
    ) -> tuple[np.ndarray, list[tuple[float, float]]]:
        """Holt-Winters exponential smoothing with trend and seasonality."""
        seasonal_periods = kwargs.get('seasonal_periods', self._detect_seasonal_period(data))
        trend = kwargs.get('trend', 'add')
        seasonal = kwargs.get('seasonal', 'add')

        if len(data) < 2 * seasonal_periods:
            # Fall back to simple exponential smoothing
            return self._exp_smoothing_forecast(data, horizon, confidence)

        model = ExponentialSmoothing(
            data,
            trend=trend,
            seasonal=seasonal,
            seasonal_periods=seasonal_periods
        ).fit()

        forecast = model.forecast(horizon)
        pred = model.get_prediction(len(data), len(data) + horizon - 1)
        conf_int = pred.conf_int(alpha=1-confidence)
        conf_list = [(float(row[0]), float(row[1])) for row in conf_int]

        return forecast, conf_list

    def _arima_forecast(
        self, data: np.ndarray, horizon: int, confidence: float = 0.95, **kwargs: Any
    ) -> tuple[np.ndarray, list[tuple[float, float]]]:
        """ARIMA forecast with auto-order selection."""
        order = kwargs.get('order', self._select_arima_order(data))
        seasonal_order = kwargs.get('seasonal_order', (0, 0, 0, 0))

        try:
            model = ARIMA(data, order=order, seasonal_order=seasonal_order).fit()
            forecast = model.forecast(horizon)

            # Confidence intervals
            pred = model.get_forecast(horizon)
            conf_int = pred.conf_int(alpha=1-confidence)
            conf_list = [(float(row[0]), float(row[1])) for row in conf_int]

            return forecast, conf_list
        except Exception:
            # Fallback to simple methods
            return self._exp_smoothing_forecast(data, horizon, confidence)

    def _forecast_in_sample(
        self, train_data: np.ndarray, steps: int, method: ForecastMethod, **kwargs: Any
    ) -> np.ndarray:
        """Generate forecast for in-sample validation."""
        if method == ForecastMethod.MOVING_AVERAGE:
            return self._moving_average_forecast(train_data, steps)[0]
        elif method in (ForecastMethod.EXPONENTIAL_SMOOTHING, ForecastMethod.HOLT_WINTERS):
            return self._exp_smoothing_forecast(train_data, steps)[0]
        elif method == ForecastMethod.ARIMA:
            return self._arima_forecast(train_data, steps)[0]
        return np.zeros(steps)

    # ------------------------------------------------------------------ #
    # Helper Methods
    # ------------------------------------------------------------------ #

    def _prepare_time_series(self, target: str, time_column: str) -> np.ndarray:
        """Extract and sort time series data."""
        if self.df.engine == "pandas":
            df = self.df.native[[time_column, target]].copy()
            df[time_column] = pd.to_datetime(df[time_column])
            df = df.sort_values(time_column)
            return df[target].to_numpy(dtype=float)
        else:
            import polars as pl
            df = self.df.native.select([time_column, target]).sort(time_column)
            return df[target].to_numpy()

    def _get_last_timestamp(self, time_column: str) -> datetime:
        if self.df.engine == "pandas":
            return pd.to_datetime(self.df.native[time_column]).max().to_pydatetime()
        import polars as pl
        return self.df.native.select(pl.col(time_column).max()).to_series()[0]

    def _infer_frequency(self, time_column: str) -> str:
        """Infer time frequency from time column."""
        if self.df.engine == "pandas":
            times = pd.to_datetime(self.df.native[time_column]).sort_values()
        else:
            import polars as pl
            times = self.df.native.select(pl.col(time_column)).sort(time_column).to_series()
            times = pl.to_datetime(times).sort()

        if len(times) < 2:
            return 'D'

        diffs = np.diff([t.value for t in times[:min(100, len(times))]])
        median_diff = np.median(diffs)

        if median_diff <= 3600 * 1e9:  # seconds
            return 'S'
        elif median_diff <= 60 * 60 * 1e9:  # minutes
            return 'T'
        elif median_diff <= 24 * 3600 * 1e9:  # hours
            return 'H'
        elif median_diff <= 7 * 24 * 3600 * 1e9:  # days
            return 'D'
        elif median_diff <= 30 * 24 * 3600 * 1e9:  # weeks
            return 'W'
        return 'M'

    def _generate_timestamps(self, last_time: datetime, horizon: int, freq: str) -> list[datetime]:
        from pandas.tseries.frequencies import to_offset
        offset = to_offset(freq)
        return [last_time + offset * (i + 1) for i in range(horizon)]

    def _detect_seasonal_period(self, data: np.ndarray) -> int:
        """Detect seasonal period using autocorrelation."""
        from statsmodels.tsa.stattools import acf
        if len(data) < 20:
            return 7  # default weekly
        acf_vals = acf(data, nlags=min(50, len(data)//2))
        # Find first significant peak after lag 1
        for i in range(2, len(acf_vals)):
            if acf_vals[i] > 0.3 and acf_vals[i] > acf_vals[i-1] and acf_vals[i] > acf_vals[i+1] if i+1 < len(acf_vals) else True:
                return i
        return 7  # default weekly

    def _select_arima_order(self, data: np.ndarray) -> tuple[int, int, int]:
        """Simple ARIMA order selection using AIC."""
        best_aic = np.inf
        best_order = (1, 1, 1)

        for p in range(3):
            for d in range(2):
                for q in range(3):
                    if p == 0 and d == 0 and q == 0:
                        continue
                    try:
                        model = ARIMA(data, order=(p, d, q)).fit()
                        if model.aic < best_aic:
                            best_aic = model.aic
                            best_order = (p, d, q)
                    except Exception:
                        continue
        return best_order

    def _compute_metrics(self, actual: np.ndarray, forecast: np.ndarray) -> dict[str, float]:
        """Compute forecast accuracy metrics."""
        min_len = min(len(actual), len(forecast))
        actual = actual[:min_len]
        forecast = forecast[:min_len]

        mae = np.mean(np.abs(actual - forecast))
        mse = np.mean((actual - forecast)**2)
        rmse = np.sqrt(mse)
        mape = np.mean(np.abs((actual - forecast) / np.maximum(np.abs(actual), 1e-8))) * 100

        return {
            'mae': float(mae),
            'mse': float(mse),
            'rmse': float(rmse),
            'mape': float(mape),
        }

    def _detect_trend(self, data: np.ndarray) -> str:
        """Detect overall trend direction."""
        if len(data) < 3:
            return "stable"
        x = np.arange(len(data))
        slope, _, _, _, _ = stats.linregress(x, data)
        if slope > 0.01 * np.std(data):
            return "increasing"
        elif slope < -0.01 * np.std(data):
            return "decreasing"
        return "stable"

    def _detect_seasonality(self, data: np.ndarray) -> dict[str, Any] | None:
        """Detect seasonality using seasonal decomposition."""
        try:
            period = self._detect_seasonal_period(data)
            if len(data) < 2 * period:
                return None

            result = seasonal_decompose(data, model='additive', period=period)
            seasonal_strength = 1 - np.var(result.resid[~np.isnan(result.resid)]) / np.var(
                result.seasonal[~np.isnan(result.seasonal)] + result.resid[~np.isnan(result.resid)]
            )
            return {
                'detected': True,
                'period': period,
                'strength': float(max(0, min(1, seasonal_strength))),
            }
        except Exception:
            return None

    def _generate_interpretation(
        self, forecast: np.ndarray, trend: str, seasonality: dict | None, metrics: dict
    ) -> str:
        parts = [
            f"Forecast projects {trend} trend over the next period.",
        ]

        if seasonality and seasonality.get('detected'):
            parts.append(
                f"Seasonality detected with period {seasonality['period']} "
                f"(strength: {seasonality['strength']:.1%})."
            )

        if metrics:
            parts.append(
                f"In-sample accuracy: MAE={metrics.get('mae', 0):.2f}, "
                f"RMSE={metrics.get('rmse', 0):.2f}, MAPE={metrics.get('mape', 0):.1f}%."
            )

        forecast_change = forecast[-1] - forecast[0] if len(forecast) > 1 else 0
        if abs(forecast_change) > 0.05 * np.abs(forecast[0]):
            direction = "increase" if forecast_change > 0 else "decrease"
            parts.append(f"Expected {direction} of {abs(forecast_change/forecast[0]*100):.1f}% over forecast horizon.")

        return " ".join(parts)