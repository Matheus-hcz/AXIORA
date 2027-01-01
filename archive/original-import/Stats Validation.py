"""Utilitários estatísticos de validação do PosturaLab v2.0 (PL-18 / benchmarks).

Implementa (em Python puro, sem depender de SciPy/pandas):
- MAE, RMSE e Viés médio na unidade original (deg ou cm).
- Bland–Altman para múltiplas medições por indivíduo (Bland & Altman, 2007 —
  evita o erro algébrico de 1999).
- ICC(2,1) (two-way random, absolute agreement, single measurement) —
  Koo & Li (2016).
- TEM / SEM e MDC₉₅ (CR₉₅) com tabela t de Student para amostras pequenas —
  Hopkins (2000), Weir (2005) e Bartlett & Frost (2008).

Referência completa: `docs/validation-protocol.md` e `docs/references.md`.
"""

from __future__ import annotations

import math
import statistics
from dataclasses import dataclass
from typing import Mapping, Sequence

# Valores críticos bicaudais t_{0.975, df} (α = 0.05) para pilotos pequenos (Hopkins, 2000)
_T_975: Mapping[int, float] = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571,
    6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
    11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131,
    16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086,
    25: 2.060, 30: 2.042, 40: 2.021, 60: 2.000, 120: 1.980,
}


def t_critical_95(df: int) -> float:
    """Retorna t_{0.975, df} conservador (para df >= 120 aproxima 1.96)."""
    if df <= 0:
        raise ValueError("df deve ser >= 1.")
    if df in _T_975:
        return _T_975[df]
    if df > 120:
        return 1.96
    # Interpola conservadoramente usando o menor df tabelado <= df
    lower = max(k for k in _T_975 if k < df)
    return _T_975[lower]


@dataclass(frozen=True)
class AgreementResult:
    n_subjects: int
    n_pairs: int
    mae: float
    rmse: float
    bias: float
    sd_total: float
    loa_lower: float
    loa_upper: float
    method: str = "Bland-Altman 2007 (one-way ANOVA repeated measures)"


def compute_agreement_repeated(
    pairs_by_subject: Sequence[Sequence[tuple[float, float]]],
) -> AgreementResult:
    """Calcula MAE, RMSE, viés e LoA 95% respeitando múltiplas réplicas por sujeito.

    Cada elemento de `pairs_by_subject` é uma lista de tuplas `(estimado, referencia)`
    para um mesmo indivíduo (permite número desbalanceado de réplicas).
    Fórmula de variância baseada em Bland & Altman (2007, J Biopharm Stat 17:571-582).
    """
    subject_diffs: list[list[float]] = []
    all_diffs: list[float] = []

    for subj in pairs_by_subject:
        if not subj:
            continue
        diffs = [est - ref for est, ref in subj]
        subject_diffs.append(diffs)
        all_diffs.extend(diffs)

    n_subj = len(subject_diffs)
    n_total = len(all_diffs)
    if n_subj < 2 or n_total <= n_subj:
        raise ValueError("São necessários ao menos 2 sujeitos e réplicas repetidas.")

    mae = sum(abs(d) for d in all_diffs) / n_total
    rmse = math.sqrt(sum(d * d for d in all_diffs) / n_total)
    bias = sum(all_diffs) / n_total

    # ANOVA de uma via sobre as diferenças d_{ij}
    ss_within = 0.0
    ss_between = 0.0
    sum_m2 = 0.0
    for diffs in subject_diffs:
        m_i = len(diffs)
        mean_i = sum(diffs) / m_i
        ss_within += sum((d - mean_i) ** 2 for d in diffs)
        ss_between += m_i * (mean_i - bias) ** 2
        sum_m2 += m_i * m_i

    ms_within = ss_within / (n_total - n_subj)
    ms_between = ss_between / (n_subj - 1)

    # Fator corretivo de Bland & Altman (2007): divide pela expressão de m_i (corrige 1999)
    denom = ((n_total * n_total) - sum_m2) / ((n_subj - 1) * n_total)
    var_between = max(0.0, (ms_between - ms_within) / denom)
    var_total = var_between + ms_within
    sd_total = math.sqrt(var_total)

    loa_lower = bias - 1.96 * sd_total
    loa_upper = bias + 1.96 * sd_total

    return AgreementResult(
        n_subjects=n_subj,
        n_pairs=n_total,
        mae=round(mae, 4),
        rmse=round(rmse, 4),
        bias=round(bias, 4),
        sd_total=round(sd_total, 4),
        loa_lower=round(loa_lower, 4),
        loa_upper=round(loa_upper, 4),
    )


@dataclass(frozen=True)
class RepeatabilityResult:
    n_subjects: int
    n_trials: int
    tem_sem: float
    t_used: float
    mdc_95: float
    icc_2_1: float
    note: str


def compute_repeatability_matrix(
    trials_by_subject: Sequence[Sequence[float]],
) -> RepeatabilityResult:
    """Calcula ICC(2,1), TEM/SEM e MDC₉₅ (CR₉₅) para matriz balanceada n × k."""
    n = len(trials_by_subject)
    if n < 2:
        raise ValueError("São necessários ao menos 2 sujeitos.")
    k = len(trials_by_subject[0])
    if k < 2 or any(len(row) != k for row in trials_by_subject):
        raise ValueError("A matriz deve ser balanceada com pelo menos 2 tentativas por sujeito.")

    grand_mean = sum(x for row in trials_by_subject for x in row) / (n * k)
    row_means = [sum(row) / k for row in trials_by_subject]
    col_means = [sum(trials_by_subject[i][j] for i in range(n)) / n for j in range(k)]

    ss_r = k * sum((rm - grand_mean) ** 2 for rm in row_means)
    ss_c = n * sum((cm - grand_mean) ** 2 for cm in col_means)
    ss_tot = sum((x - grand_mean) ** 2 for row in trials_by_subject for x in row)
    ss_e = max(0.0, ss_tot - ss_r - ss_c)

    ms_r = ss_r / (n - 1)
    ms_c = ss_c / (k - 1)
    ms_e = ss_e / ((n - 1) * (k - 1))

    # ICC(2,1): two-way random effects, absolute agreement, single measurement (Koo & Li, 2016)
    icc_denom = ms_r + (k - 1) * ms_e + (k * (ms_c - ms_e)) / n
    icc_2_1 = (ms_r - ms_e) / icc_denom if icc_denom > 0 else 0.0

    # TEM / SEM intra-sujeito (raiz do quadrado médio residual)
    tem_sem = math.sqrt(ms_e)
    df = (n - 1) * (k - 1)
    t_val = t_critical_95(df)
    mdc_95 = t_val * math.sqrt(2.0) * tem_sem

    note = (
        "Amostra pequena: usando t de Student conservador (Hopkins, 2000)."
        if n < 30
        else "Amostra grande (n >= 30)."
    )
    return RepeatabilityResult(
        n_subjects=n,
        n_trials=k,
        tem_sem=round(tem_sem, 4),
        t_used=round(t_val, 3),
        mdc_95=round(mdc_95, 4),
        icc_2_1=round(icc_2_1, 4),
        note=note,
    )


if __name__ == "__main__":
    # Smoke test com dados sintéticos (6 adultos × 3 capturas independentes)
    synth_trials = [
        [61.2, 61.6, 61.4],
        [54.8, 55.4, 55.1],
        [67.0, 66.5, 67.3],
        [58.5, 59.0, 58.2],
        [63.9, 64.2, 63.5],
        [51.7, 52.1, 51.9],
    ]
    rep = compute_repeatability_matrix(synth_trials)
    print("Repeatability (synthetic):", rep)

    synth_pairs = [
        [(61.2, 60.0), (61.6, 60.2), (61.4, 60.1)],
        [(54.8, 56.0), (55.4, 55.8)],  # desbalanceado propositalmente
        [(67.0, 65.5), (66.5, 65.9), (67.3, 66.0)],
        [(58.5, 58.0), (59.0, 58.1), (58.2, 57.9)],
        [(63.9, 62.7), (64.2, 63.0), (63.5, 62.9)],
        [(51.7, 52.2), (52.1, 52.5)],
    ]
    agr = compute_agreement_repeated(synth_pairs)
    print("Agreement (synthetic):", agr)