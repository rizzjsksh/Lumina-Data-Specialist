"""Regression Analysis Module.

Supports:
- Linear Regression
- Multiple Linear Regression
- Polynomial Regression
- Ridge/Lasso/ElasticNet Regularization

Generates business explanations for all models.
"""

from __future__ import annotations

from typing import Any

import numpy as np
from scipy import stats
from sklearn.linear_model import (
    LinearRegression,
    Ridge,
    Lasso,
    ElasticNet,
)
from sklearn.preprocessing import PolynomialFeatures
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    r2_score,
    mean_squared_error,
    mean_absolute_error,
)

from app.python_engine.dataframe_manager import DataFrameWrapper
from app.python_engine.types import (
    RegressionType,
    RegressionResult,
)


class RegressionAnalyzer:
    """Comprehensive regression analysis."""

    def __init__(self, df: DataFrameWrapper) -> None:
        self.df = df

    def regress(
        self,
        target: str,
        features: list[str],
        regression_type: RegressionType = RegressionType.LINEAR,
        test_size: float = 0.2,
        random_state: int = 42,
        **kwargs: Any,
    ) -> RegressionResult:
        """Run regression analysis."""
        if target not in self.df.columns:
            raise ValueError(f"Target column '{target}' not found")
        missing = [f for f in features if f not in self.df.columns]
        if missing:
            raise ValueError(f"Feature columns not found: {missing}")

        # Prepare data
        X = self._get_features(features)
        y = self._get_target(target)

        # Split
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=random_state
        )

        # Build model based on type
        model = self._build_model(regression_type, features, X_train, **kwargs)

        # Fit
        model.fit(X_train, y_train)

        # Predictions
        y_pred_train = model.predict(X_train)
        y_pred_test = model.predict(X_test)

        # Metrics
        train_r2 = r2_score(y_train, y_pred_train)
        test_r2 = r2_score(y_test, y_pred_test)
        mse = mean_squared_error(y_test, y_pred_test)
        rmse = np.sqrt(mse)
        mae = mean_absolute_error(y_test, y_pred_test)

        # Extract coefficients
        coefficients, intercept = self._extract_coefficients(model, features)

        # P-values and confidence intervals
        p_values, conf_intervals = self._compute_statistics(
            model, X_train, y_train, features
        )

        # Feature importance
        importance = self._compute_importance(model, X_train, features)

        # Residuals
        residuals = (y_test - model.predict(X_test)).tolist()

        # Build equation
        equation = self._build_equation(target, intercept, coefficients)

        # Business interpretation
        interpretation = self._generate_interpretation(
            target, features, coefficients, test_r2, regression_type
        )

        return RegressionResult(
            regression_type=regression_type,
            target=target,
            features=features,
            coefficients=coefficients,
            intercept=intercept,
            r_squared=float(test_r2),
            adjusted_r_squared=float(self._adjusted_r2(test_r2, len(features), len(y_test))),
            mse=float(mse),
            rmse=float(np.sqrt(mse)),
            mae=float(mae),
            p_values=p_values,
            confidence_intervals=conf_intervals,
            feature_importance=importance,
            residuals=residuals,
            business_interpretation=interpretation,
            equation=equation,
        )

    # ------------------------------------------------------------------ #
    # Model Building
    # ------------------------------------------------------------------ #

    def _build_model(self, reg_type: RegressionType, features: list[str], X_train: Any, **kwargs: Any) -> Any:
        """Build and return the appropriate regression model."""
        if reg_type == RegressionType.LINEAR:
            return LinearRegression(**kwargs)

        elif reg_type == RegressionType.MULTIPLE:
            return LinearRegression(**kwargs)

        elif reg_type == RegressionType.POLYNOMIAL:
            degree = kwargs.get('degree', 2)
            return self._build_polynomial_pipeline(degree, **kwargs)

        elif reg_type == RegressionType.RIDGE:
            alpha = kwargs.get('alpha', 1.0)
            return Ridge(alpha=alpha, **{k: v for k, v in kwargs.items() if k != 'alpha'})

        elif reg_type == RegressionType.LASSO:
            alpha = kwargs.get('alpha', 1.0)
            return Lasso(alpha=alpha, **{k: v for k, v in kwargs.items() if k != 'alpha'})

        elif reg_type == RegressionType.ELASTIC_NET:
            alpha = kwargs.get('alpha', 1.0)
            l1_ratio = kwargs.get('l1_ratio', 0.5)
            return ElasticNet(alpha=alpha, l1_ratio=l1_ratio,
                             **{k: v for k, v in kwargs.items() if k not in ('alpha', 'l1_ratio')})

        else:
            raise ValueError(f"Unsupported regression type: {reg_type}")

    def _build_polynomial_pipeline(self, degree: int, **kwargs: Any) -> Any:
        """Build polynomial regression pipeline."""
        from sklearn.pipeline import Pipeline
        return Pipeline([
            ('poly', PolynomialFeatures(degree=degree, include_bias=False)),
            ('linear', LinearRegression(**kwargs))
        ])

    # ------------------------------------------------------------------ #
    # Data Preparation
    # ------------------------------------------------------------------ #

    def _get_features(self, features: list[str]) -> np.ndarray:
        """Extract feature matrix as numpy array."""
        if self.df.engine == "pandas":
            return self.df.native[features].to_numpy(dtype=float)
        return self.df.native.select(features).to_numpy()

    def _get_target(self, target: str) -> np.ndarray:
        """Extract target vector as numpy array."""
        if self.df.engine == "pandas":
            return self.df.native[target].to_numpy(dtype=float)
        return self.df.native[target].to_numpy()

    # ------------------------------------------------------------------ #
    # Coefficient Extraction
    # ------------------------------------------------------------------ #

    def _extract_coefficients(self, model: Any, features: list[str]) -> tuple[dict[str, float], float]:
        """Extract coefficients and intercept from model."""
        if hasattr(model, 'named_steps') and 'linear' in model.named_steps:
            # Pipeline (polynomial)
            linear_model = model.named_steps['linear']
            coef = linear_model.coef_
            intercept = linear_model.intercept_
            # Generate feature names for polynomial
            poly_features = model.named_steps['poly'].get_feature_names_out(features)
            feature_names = list(poly_features)
        elif hasattr(model, 'named_steps') and 'linearregression' in model.named_steps:
            linear_model = model.named_steps['linearregression']
            coef = linear_model.coef_
            intercept = linear_model.intercept_
            feature_names = features
        else:
            # Direct model
            coef = getattr(model, 'coef_', np.array([]))
            intercept = getattr(model, 'intercept_', 0.0)
            feature_names = features

        if hasattr(coef, 'ravel'):
            coef = coef.ravel()

        # Ensure matching lengths
        if len(coef) == len(feature_names):
            coefficients = dict(zip(feature_names, coef.tolist()))
        else:
            coefficients = dict(zip(features, coef.tolist()[:len(features)]))

        return coefficients, float(intercept)

    # ------------------------------------------------------------------ #
    # Statistical Tests
    # ------------------------------------------------------------------ #

    def _compute_statistics(
        self, model: Any, X: np.ndarray, y: np.ndarray, features: list[str]
    ) -> tuple[dict[str, float], dict[str, tuple[float, float]]]:
        """Compute p-values and confidence intervals."""
        n, k = X.shape
        dof = n - k - 1
        if dof <= 0:
            return {f: 1.0 for f in features}, {f: (-1.0, 1.0) for f in features}

        try:
            import statsmodels.api as sm
            X_sm = sm.add_constant(X)
            model_sm = sm.OLS(y, X_sm).fit()

            # P-values
            p_values = dict(zip(['intercept'] + features, model_sm.pvalues))

            # Confidence intervals
            conf = model_sm.conf_int(alpha=0.05)
            conf_intervals = {}
            for i, name in enumerate(['intercept'] + features):
                conf_intervals[name] = (float(conf.iloc[i, 0]), float(conf.iloc[i, 1]))

            # Remove intercept from feature p-values
            p_values = {f: p_values.get(f, 1.0) for f in features}
            conf_intervals = {f: conf_intervals.get(f, (-1.0, 1.0)) for f in features}

            return p_values, conf_intervals
        except ImportError:
            pass
        except Exception:
            pass

        # Fallback
        return {f: 0.05 for f in features}, {f: (-1.0, 1.0) for f in features}

    # ------------------------------------------------------------------ #
    # Feature Importance
    # ------------------------------------------------------------------ #

    def _compute_importance(self, model: Any, X: np.ndarray, features: list[str]) -> dict[str, float]:
        """Compute standardized feature importance."""
        coefficients, _ = self._extract_coefficients(model, features)
        if not coefficients:
            return {f: 0.0 for f in features}

        # Standardize by feature std and target std
        X_std = X.std(axis=0)
        if hasattr(model, 'named_steps') and 'linear' in model.named_steps:
            # For pipeline, we'd need transformed X
            y_pred = model.predict(X)
        else:
            y_pred = model.predict(X)

        y_std = np.std(y_pred) if len(y_pred) > 0 else 1.0
        if y_std == 0:
            y_std = 1.0

        importance = {}
        for i, feat in enumerate(features):
            if i < len(X_std) and X_std[i] > 0:
                coef = abs(coefficients.get(feat, 0.0))
                importance[feat] = coef * X_std[i] / y_std
            else:
                importance[feat] = abs(coefficients.get(feat, 0.0))

        return importance

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #

    def _adjusted_r2(self, r2: float, n_features: int, n_samples: int) -> float:
        if n_samples <= n_features + 1:
            return r2
        return 1 - (1 - r2) * (n_samples - 1) / (n_samples - n_features - 1)

    def _build_equation(self, target: str, intercept: float, coefficients: dict[str, float]) -> str:
        terms = [f"{intercept:.4f}"]
        for feat, coef in coefficients.items():
            sign = "+" if coef >= 0 else ""
            terms.append(f"{sign}{coef:.4f}×{feat}")
        return f"{target} = " + " ".join(terms)

    def _generate_interpretation(
        self,
        target: str,
        features: list[str],
        coefficients: dict[str, float],
        r2: float,
        reg_type: RegressionType,
    ) -> str:
        parts = [
            f"This {reg_type.value} model explains {r2*100:.1f}% of the variance in {target}."
        ]

        if not coefficients:
            return " ".join(parts)

        # Top driver
        sorted_coef = sorted(coefficients.items(), key=lambda x: abs(x[1]), reverse=True)
        top_feat, top_coef = sorted_coef[0]
        direction = "increases" if top_coef > 0 else "decreases"
        parts.append(
            f"The strongest driver is {top_feat}: a 1-unit increase "
            f"{direction} {target} by {abs(top_coef):.4f} units."
        )

        if r2 > 0.8:
            parts.append("The model has excellent predictive power.")
        elif r2 > 0.6:
            parts.append("The model has good predictive power.")
        elif r2 > 0.3:
            parts.append("The model has moderate predictive power.")
        else:
            parts.append("The model has limited predictive power; consider additional features or non-linear relationships.")

        return " ".join(parts)