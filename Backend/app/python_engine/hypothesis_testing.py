"""Hypothesis Testing Module.

Supports:
- T-tests (one-sample, two-sample, paired)
- Chi-square tests
- ANOVA (one-way, two-way)
- Non-parametric tests (Mann-Whitney, Wilcoxon, Kruskal-Wallis)
- Normality tests (Shapiro-Wilk)
- Variance tests (Levene)
"""

from __future__ import annotations

from typing import Any

import numpy as np
from scipy import stats

from app.python_engine.dataframe_manager import DataFrameWrapper
from app.python_engine.types import (
    TestType,
    HypothesisTestResult,
)


class HypothesisTester:
    """Statistical hypothesis testing with business-friendly interpretations."""

    def __init__(self, df: DataFrameWrapper) -> None:
        self.df = df

    def test(
        self,
        test_type: TestType,
        columns: list[str],
        **kwargs: Any,
    ) -> HypothesisTestResult:
        """Run the specified hypothesis test."""
        if test_type == TestType.T_TEST_ONE_SAMPLE:
            return self._t_test_one_sample(columns[0], **kwargs)
        elif test_type == TestType.T_TEST_TWO_SAMPLE:
            return self._t_test_two_sample(columns[0], columns[1], **kwargs)
        elif test_type == TestType.T_TEST_PAIRED:
            return self._t_test_paired(columns[0], columns[1], **kwargs)
        elif test_type == TestType.CHI_SQUARE:
            return self._chi_square(columns[0], columns[1], **kwargs)
        elif test_type == TestType.ANOVA_ONE_WAY:
            return self._anova_one_way(columns[0], columns[1], **kwargs)
        elif test_type == TestType.ANOVA_TWO_WAY:
            return self._anova_two_way(columns[0], columns[1], columns[2], **kwargs)
        elif test_type == TestType.MANN_WHITNEY:
            return self._mann_whitney(columns[0], columns[1], **kwargs)
        elif test_type == TestType.WILCOXON:
            return self._wilcoxon(columns[0], columns[1], **kwargs)
        elif test_type == TestType.KRUSKAL_WALLIS:
            return self._kruskal_wallis(columns[0], columns[1], **kwargs)
        elif test_type == TestType.LEVENE:
            return self._levene(columns[0], columns[1], **kwargs)
        elif test_type == TestType.SHAPIRO_WILK:
            return self._shapiro_wilk(columns[0], **kwargs)
        else:
            raise ValueError(f"Unsupported test type: {test_type}")

    # ------------------------------------------------------------------ #
    # T-Tests
    # ------------------------------------------------------------------ #

    def _t_test_one_sample(
        self,
        column: str,
        popmean: float = 0.0,
        alternative: str = "two-sided",
    ) -> HypothesisTestResult:
        """One-sample t-test."""
        values = self._get_clean_values(column)
        if len(values) < 2:
            raise ValueError("Need at least 2 observations")

        stat, p = stats.ttest_1samp(values, popmean, alternative=alternative)
        effect_size = (np.mean(values) - popmean) / np.std(values, ddof=1)

        return HypothesisTestResult(
            test_type=TestType.T_TEST_ONE_SAMPLE,
            statistic=float(stat),
            p_value=float(p),
            degrees_of_freedom=len(values) - 1,
            effect_size=float(effect_size),
            confidence_interval=self._ci_mean(values, popmean),
            reject_null=p < 0.05,
            interpretation=self._interpret_ttest(p, np.mean(values), popmean, alternative),
            assumptions_met=self._check_normality(values),
        )

    def _t_test_two_sample(
        self,
        column1: str,
        column2: str,
        equal_var: bool = False,
        alternative: str = "two-sided",
    ) -> HypothesisTestResult:
        """Two-sample (independent) t-test."""
        v1 = self._get_clean_values(column1)
        v2 = self._get_clean_values(column2)

        if len(v1) < 2 or len(v2) < 2:
            raise ValueError("Need at least 2 observations per group")

        stat, p = stats.ttest_ind(v1, v2, equal_var=equal_var, alternative=alternative)
        # Cohen's d
        pooled_std = np.sqrt(((len(v1)-1)*np.var(v1, ddof=1) + (len(v2)-1)*np.var(v2, ddof=1)) / (len(v1) + len(v2) - 2))
        effect_size = (np.mean(v1) - np.mean(v2)) / pooled_std

        return HypothesisTestResult(
            test_type=TestType.T_TEST_TWO_SAMPLE,
            statistic=float(stat),
            p_value=float(p),
            degrees_of_freedom=len(v1) + len(v2) - 2,
            effect_size=float(effect_size),
            confidence_interval=self._ci_diff_means(v1, v2),
            reject_null=p < 0.05,
            interpretation=self._interpret_ttest(p, np.mean(v1), np.mean(v2), alternative),
            assumptions_met=self._check_normality(v1) and self._check_normality(v2),
            assumptions_notes=self._assumptions_notes(v1, v2),
        )

    def _t_test_paired(
        self,
        column1: str,
        column2: str,
        alternative: str = "two-sided",
    ) -> HypothesisTestResult:
        """Paired t-test."""
        v1 = self._get_values(column1)
        v2 = self._get_values(column2)

        # Keep only rows where both are valid
        mask = np.isfinite(v1) & np.isfinite(v2)
        v1_clean = v1[mask]
        v2_clean = v2[mask]

        if len(v1_clean) < 2:
            raise ValueError("Need at least 2 paired observations")

        stat, p = stats.ttest_rel(v1_clean, v2_clean, alternative=alternative)
        diff = v1_clean - v2_clean
        effect_size = np.mean(diff) / np.std(diff, ddof=1)

        return HypothesisTestResult(
            test_type=TestType.T_TEST_PAIRED,
            statistic=float(stat),
            p_value=float(p),
            degrees_of_freedom=len(v1_clean) - 1,
            effect_size=float(effect_size),
            confidence_interval=self._ci_mean(diff, 0),
            reject_null=p < 0.05,
            interpretation=self._interpret_ttest(p, np.mean(v1_clean), np.mean(v2_clean), alternative),
            assumptions_met=self._check_normality(v1_clean - v2_clean),
        )

    # ------------------------------------------------------------------ #
    # Chi-Square
    # ------------------------------------------------------------------ #

    def _chi_square(
        self,
        column1: str,
        column2: str,
        **kwargs: Any,
    ) -> HypothesisTestResult:
        """Chi-square test of independence."""
        if self.df.engine == "pandas":
            ct = pd.crosstab(self.df.native[column1], self.df.native[column2])
        else:
            import polars as pl
            ct = self.df.native.select([column1, column2]).to_pandas()
            ct = pd.crosstab(ct[column1], ct[column2])

        stat, p, dof, expected = stats.chi2_contingency(ct)
        effect_size = np.sqrt(stat / (ct.sum().sum() * min(ct.shape) - 1))

        return HypothesisTestResult(
            test_type=TestType.CHI_SQUARE,
            statistic=float(stat),
            p_value=float(p),
            degrees_of_freedom=int(dof),
            effect_size=float(effect_size),
            reject_null=p < 0.05,
            interpretation=self._interpret_chi2(p, ct),
            assumptions_met=(expected >= 5).all(),
            assumptions_notes=[
                f"Expected frequencies >= 5: {((expected >= 5).sum()) / expected.size * 100:.0f}% of cells"
            ] if not (expected >= 5).all() else [],
        )

    # ------------------------------------------------------------------ #
    # ANOVA
    # ------------------------------------------------------------------ #

    def _anova_one_way(
        self,
        value_column: str,
        group_column: str,
        **kwargs: Any,
    ) -> HypothesisTestResult:
        """One-way ANOVA."""
        groups = []
        for name, group in self._get_group_by_group_by(group_column):
            values = self._get_clean_values(value_column)
            groups.append(values)

        if len(groups) < 2:
            raise ValueError("Need at least 2 groups")

        stat, p = stats.f_oneway(*groups)
        # Eta-squared effect size
        all_values = np.concatenate(groups)
        grand_mean = np.mean(all_values)
        ss_between = sum(len(g) * (np.mean(g) - grand_mean)**2 for g in groups)
        ss_total = sum((v - grand_mean)**2 for v in all_values)
        eta_squared = ss_between / ss_total if ss_total > 0 else 0

        return HypothesisTestResult(
            test_type=TestType.ANOVA_ONE_WAY,
            statistic=float(stat),
            p_value=float(p),
            degrees_of_freedom=len(groups) - 1,
            effect_size=float(eta_squared),
            reject_null=p < 0.05,
            interpretation=self._interpret_anova(p, len(groups)),
            assumptions_met=self._check_anova_assumptions(groups),
            assumptions_notes=self._anova_assumption_notes(groups),
        )

    def _anova_two_way(
        self,
        value_column: str,
        factor1_column: str,
        factor2_column: str,
        **kwargs: Any,
    ) -> HypothesisTestResult:
        """Two-way ANOVA (simplified)."""
        try:
            import statsmodels.api as sm
            from statsmodels.formula.api import ols

            if self.df.engine == "pandas":
                df = self.df.native[[value_column, factor1_column, factor2_column]].copy()
            else:
                df = self.df.native.select([value_column, factor1_column, factor2_column]).to_pandas()

            formula = f"{value_column} ~ C({factor1_column}) + C({factor2_column}) + C({factor1_column}):C({factor2_column})"
            model = ols(formula, data=df).fit()
            anova_table = sm.stats.anova_lm(model, typ=2)

            stat = float(anova_table['F'].iloc[0])
            p = float(anova_table['PR(>F)'].iloc[0])
            dof = int(anova_table['df'].iloc[0])

            return HypothesisTestResult(
                test_type=TestType.ANOVA_TWO_WAY,
                statistic=stat,
                p_value=p,
                degrees_of_freedom=dof,
                effect_size=float(anova_table['sum_sq'].iloc[0] / anova_table['sum_sq'].sum()),
                reject_null=p < 0.05,
                interpretation=self._interpret_anova(p, 2),
            )
        except ImportError:
            return HypothesisTestResult(
                test_type=TestType.ANOVA_TWO_WAY,
                statistic=0.0,
                p_value=1.0,
                reject_null=False,
                interpretation="statsmodels not available for two-way ANOVA",
            )

    # ------------------------------------------------------------------ #
    # Non-parametric Tests
    # ------------------------------------------------------------------ #

    def _mann_whitney(
        self,
        column1: str,
        column2: str,
        alternative: str = "two-sided",
    ) -> HypothesisTestResult:
        """Mann-Whitney U test (Wilcoxon rank-sum)."""
        v1 = self._get_clean_values(column1)
        v2 = self._get_clean_values(column2)

        stat, p = stats.mannwhitneyu(v1, v2, alternative=alternative)
        # Rank-biserial correlation as effect size
        n1, n2 = len(v1), len(v2)
        effect_size = 2 * stat / (n1 * n2) - 1

        return HypothesisTestResult(
            test_type=TestType.MANN_WHITNEY,
            statistic=float(stat),
            p_value=float(p),
            effect_size=float(effect_size),
            reject_null=p < 0.05,
            interpretation=self._interpret_mannwhitney(p, column1, column2),
            assumptions_met=True,
        )

    def _wilcoxon(
        self,
        column1: str,
        column2: str,
        alternative: str = "two-sided",
    ) -> HypothesisTestResult:
        """Wilcoxon signed-rank test (paired)."""
        v1 = self._get_values(column1)
        v2 = self._get_values(column2)

        mask = np.isfinite(v1) & np.isfinite(v2)
        v1_clean = v1[mask]
        v2_clean = v2[mask]

        if len(v1_clean) < 2:
            raise ValueError("Need at least 2 paired observations")

        stat, p = stats.wilcoxon(v1_clean, v2_clean, alternative=alternative)
        diff = v1_clean - v2_clean
        effect_size = np.mean(diff) / np.std(diff, ddof=1)

        return HypothesisTestResult(
            test_type=TestType.WILCOXON,
            statistic=float(stat),
            p_value=float(p),
            degrees_of_freedom=len(v1_clean) - 1,
            effect_size=float(effect_size),
            reject_null=p < 0.05,
            interpretation=self._interpret_wilcoxon(p, column1, column2),
            assumptions_met=True,
        )

    def _kruskal_wallis(
        self,
        value_column: str,
        group_column: str,
        **kwargs: Any,
    ) -> HypothesisTestResult:
        """Kruskal-Wallis H-test (non-parametric ANOVA)."""
        groups = []
        for name, group in self._group_by(group_column):
            values = self._get_clean_values(value_column)
            if len(group) > 0:
                groups.append(values)

        if len(groups) < 2:
            raise ValueError("Need at least 2 groups")

        stat, p = stats.kruskal(*groups)
        # Epsilon-squared effect size
        n = sum(len(g) for g in groups)
        effect_size = (stat - len(groups) + 1) / (n - len(groups)) if n > len(groups) else 0

        return HypothesisTestResult(
            test_type=TestType.KRUSKAL_WALLIS,
            statistic=float(stat),
            p_value=float(p),
            degrees_of_freedom=len(groups) - 1,
            effect_size=float(effect_size),
            reject_null=p < 0.05,
            interpretation=self._interpret_kruskal(p, len(groups)),
            assumptions_met=True,
        )

    # ------------------------------------------------------------------ #
    # Variance / Normality Tests
    # ------------------------------------------------------------------ #

    def _levene(
        self,
        column1: str,
        column2: str,
        **kwargs: Any,
    ) -> HypothesisTestResult:
        """Levene's test for equality of variances."""
        v1 = self._get_clean_values(column1)
        v2 = self._get_clean_values(column2)

        stat, p = stats.levene(v1, v2)

        return HypothesisTestResult(
            test_type=TestType.LEVENE,
            statistic=float(stat),
            p_value=float(p),
            reject_null=p < 0.05,
            interpretation=f"Levene's test {'rejects' if p < 0.05 else 'fails to reject'} equal variances.",
            assumptions_met=True,
        )

    def _shapiro_wilk(
        self,
        column: str,
        **kwargs: Any,
    ) -> HypothesisTestResult:
        """Shapiro-Wilk test for normality."""
        values = self._get_clean_values(column)
        if len(values) < 3 or len(values) > 5000:
            return HypothesisTestResult(
                test_type=TestType.SHAPIRO_WILK,
                statistic=0.0,
                p_value=1.0,
                reject_null=False,
                interpretation="Sample size outside valid range (3-5000) for Shapiro-Wilk.",
            )

        stat, p = stats.shapiro(values)

        return HypothesisTestResult(
            test_type=TestType.SHAPIRO_WILK,
            statistic=float(stat),
            p_value=float(p),
            reject_null=p < 0.05,
            interpretation=f"Data {'appears normally distributed' if p >= 0.05 else 'deviates from normality'} (Shapiro-Wilk).",
            assumptions_met=True,
        )

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #

    def _get_values(self, column: str) -> np.ndarray:
        if self.df.engine == "pandas":
            return self.df.native[column].to_numpy(dtype=float)
        return self.df.native[column].to_numpy()

    def _get_clean_values(self, column: str) -> np.ndarray:
        vals = self._get_values(column)
        return vals[np.isfinite(vals)]

    def _group_by(self, group_column: str):
        if self.df.engine == "pandas":
            return self.df.native.groupby(group_column)
        import polars as pl
        # Polars group_by returns a GroupBy object
        return self.df.native.group_by(group_column).map_groups(lambda x: x).items()

    def _get_clean_values_grouped(self, value_column: str, group_column: str) -> list[np.ndarray]:
        """Get clean values for each group."""
        if self.df.engine == "pandas":
            groups = []
            for name, group in self.df.native.groupby(self.df.native[group_column]):
                values = group[value_column].dropna().to_numpy()
                if len(values) > 0:
                    groups.append(values)
            return groups
        return []

    def _check_normality(self, values: np.ndarray) -> bool:
        if len(values) < 3 or len(values) > 5000:
            return True  # Can't test, assume met
        _, p = stats.shapiro(values[:5000])
        return p >= 0.05

    def _check_anova_assumptions(self, groups: list[np.ndarray]) -> bool:
        # Normality for each group
        for g in groups:
            if len(g) >= 3 and not self._check_normality(g):
                return False
        # Homogeneity of variances (Levene)
        try:
            _, p = stats.levene(*groups)
            return p >= 0.05
        except Exception:
            return True

    def _anova_assumption_notes(self, groups: list[np.ndarray]) -> list[str]:
        notes = []
        for i, g in enumerate(groups):
            if len(g) < 3:
                notes.append(f"Group {i}: too few observations for normality test")
            elif not self._check_normality(g):
                notes.append(f"Group {i}: may not be normally distributed")
        try:
            _, p = stats.levene(*groups)
            if p < 0.05:
                notes.append("Variances may not be equal across groups (Levene's test p < 0.05)")
        except Exception:
            pass
        return notes

    def _ci_mean(self, values: np.ndarray, popmean: float) -> tuple[float, float]:
        n = len(values)
        mean = np.mean(values)
        se = stats.sem(values)
        t = stats.t.ppf(0.975, n - 1)
        margin = t * se
        return (mean - popmean - margin, mean - popmean + margin)

    def _ci_diff_means(self, v1: np.ndarray, v2: np.ndarray) -> tuple[float, float]:
        diff = np.mean(v1) - np.mean(v2)
        se = np.sqrt(np.var(v1, ddof=1)/len(v1) + np.var(v2, ddof=1)/len(v2))
        t = stats.t.ppf(0.975, len(v1) + len(v2) - 2)
        margin = t * se
        return (diff - margin, diff + margin)

    # ------------------------------------------------------------------ #
    # Interpretations
    # ------------------------------------------------------------------ #

    def _interpret_ttest(self, p: float, mean1: float, mean2: float, alt: str) -> str:
        if p < 0.05:
            direction = "greater" if mean1 > mean2 else "less"
            if alt == "two-sided":
                direction = "different"
            return f"Significant difference detected (p={p:.4f}): mean is {direction}."
        return f"No significant difference detected (p={p:.4f})."

    def _interpret_chi2(self, p: float, ct) -> str:
        if p < 0.05:
            return f"Significant association between variables (p={p:.4f})."
        return f"No significant association (p={p:.4f})."

    def _interpret_anova(self, p: float, n_groups: int) -> str:
        if p < 0.05:
            return f"Significant differences among {n_groups} groups (p={p:.4f})."
        return f"No significant differences among {n_groups} groups (p={p:.4f})."

    def _interpret_mannwhitney(self, p: float, c1: str, c2: str) -> str:
        if p < 0.05:
            return f"Significant difference in distributions between {c1} and {c2} (p={p:.4f})."
        return f"No significant difference in distributions (p={p:.4f})."

    def _interpret_wilcoxon(self, p: float, c1: str, c2: str) -> str:
        if p < 0.05:
            return f"Significant paired difference between {c1} and {c2} (p={p:.4f})."
        return f"No significant paired difference (p={p:.4f})."

    def _interpret_kruskal(self, p: float, n_groups: int) -> str:
        if p < 0.05:
            return f"Significant differences among {n_groups} groups (p={p:.4f})."
        return f"No significant differences among {n_groups} groups (p={p:.4f})."