"""Utilitários estatísticos de validação do PosturaLab v2.0 (PL-18 / benchmarks).

Implementa:
- MAE, RMSE e Viés médio na unidade original (deg ou cm).
- Bland–Altman para múltiplas medições por indivíduo (Bland & Altman, 2007 —
  evita o erro algébrico de 1999) + IC 95% dos LoA pelo método de Zou (2013,
  J Biopharm Stat 23(4):767–785) com aproximação para medidas repetidas.
- ICC(2,1) (two-way random, absolute agreement, single measurement) —
  Koo & Li (2016) + IC 95% exato/aproximado via distribuição F (McGraw & Wong, 1996).
- TEM / SEM e MDC₉₅ (CR₉₅) com tabela t de Student para amostras pequenas —
  Hopkins (2000), Weir (2005) e Bartlett & Frost (2008).

Nota de dependência: `compute_agreement_repeated` e `compute_repeatability_matrix`
rodam em Python puro. Se `scipy` estiver instalado, também calculam automaticamente
os ICs 95% de ICC(2,1) via distribuição F; caso contrário, esses campos retornam `None`.

Referência completa: `docs/validation-protocol.md` e `docs/references.md`.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Mapping, Optional, Sequence

try:
    from scipy.stats import f as _scipy_f  # type: ignore
except ImportError:  # pragma: no cover
    _scipy_f = None

# Valores críticos bicaudais t_{0.975, df} (α = 0.05) para pilotos pequenos (Hopkins, 2000)
_T_975: Mapping[int, float] = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571,
    6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
    11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131,
    16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086,
    25: 2.060, 30: 2.042, 40: 2.021, 60: 2.000, 120: 1.980,
}

_Z_975 = 1.959963984540054


def t_critical_95(df: int) -> float:
    """Retorna t_{0.975, df} conservador (para df >= 120 aproxima 1.96)."""
    if df <= 0:
        raise ValueError("df deve ser >= 1.")
    if df in _T_975:
        return _T_975[df]
    if df > 120:
        return 1.96
    lower = max(k for k in _T_975 if k < df)
    return _T_975[lower]


@dataclass(frozen=True)
class AgreementResult:
    n_subjects: int
    n_pairs: int
    mae: float
    rmse: float
    bias: float
    bias_ci_95: tuple[float, float]
    sd_total: float
    loa_lower: float
    loa_upper: float
    loa_lower_ci_95: tuple[float, float]
    loa_upper_ci_95: tuple[float, float]
    method: str = (
        "Bland-Altman 2007 (one-way ANOVA repeated measures) "
        "+ Zou 2013 MOVER 95% CI"
    )


def _zou_2013_loa_ci(
    bias: float,
    var_bias: float,
    sd_total: float,
    var_between: float,
    ms_within: float,
    df_between: float,
    df_within: float,
    denom_c: float,
    z_loa: float = 1.96,
    z_alpha: float = _Z_975,
) -> tuple[tuple[float, float], tuple[float, float]]:
    """Calcula IC 95% para os limites de concordância usando Zou (2013, Eq. 5–7).

    Combina a variância da média (viés) com a incerteza da variância total
    (componentes entre-sujeitos e intra-sujeitos via aproximação de Satterthwaite /
    MOVER para dois componentes independentes de variância).
    """
    var_total = var_between + ms_within
    if var_total <= 0.0:
        return ((bias, bias), (bias, bias))

    # Variância da estimativa de var_between = (MS_b - MS_w) / c e var_within = MS_w
    ms_between = var_between * denom_c + ms_within
    # Variância amostral da combinação linear var_total = (1/c)*MS_b + (1 - 1/c)*MS_w
    w_b = 1.0 / denom_c
    w_w = 1.0 - w_b

    var_ms_b = (2.0 * (ms_between ** 2)) / max(1.0, df_between)
    var_ms_w = (2.0 * (ms_within ** 2)) / max(1.0, df_within)
    var_of_var_total = (w_b ** 2) * var_ms_b + (w_w ** 2) * var_ms_w

    # Graus de liberdade efetivos (Welch–Satterthwaite)
    if var_of_var_total > 0.0:
        df_eff = (2.0 * (var_total ** 2)) / var_of_var_total
    else:
        df_eff = max(1.0, df_between)

    # Aproximação MOVER de Zou (2013) para o erro padrão de z * sd_total
    # Usando o erro padrão assintótico de sd_total: se(sd) ≈ sqrt(var(var_total)) / (2 * sd)
    se_var_total = math.sqrt(var_of_var_total)
    se_sd_total = se_var_total / (2.0 * sd_total) if sd_total > 0 else 0.0

    # Termos MOVER (combinam incerteza de bias e incerteza de z_loa * sd_total)
    half_bias = z_alpha * math.sqrt(max(0.0, var_bias))
    # Ajuste de cauda para df_eff finito em pilotos pequenos
    t_eff = t_critical_95(max(1, int(round(df_eff)))) if df_eff < 120 else z_alpha
    half_sd = t_eff * z_loa * se_sd_total

    half_loa = math.sqrt(half_bias ** 2 + half_sd ** 2)
    loa_lower = bias - z_loa * sd_total
    loa_upper = bias + z_loa * sd_total

    return (
        (loa_lower - half_loa, loa_lower + half_loa),
        (loa_upper - half_loa, loa_upper + half_loa),
    )


def compute_agreement_repeated(
    pairs_by_subject: Sequence[Sequence[tuple[float, float]]],
) -> AgreementResult:
    """Calcula MAE, RMSE, viés, LoA 95% e ICs 95% respeitando réplicas repetidas.

    Cada elemento de `pairs_by_subject` é uma lista de tuplas `(estimado, referencia)`
    para um mesmo indivíduo (permite número desbalanceado de réplicas).
    Fórmula de variância baseada em Bland & Altman (2007, J Biopharm Stat 17:571-582)
    e ICs 95% baseados em Zou (2013, J Biopharm Stat 23:767-785).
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

    df_within = n_total - n_subj
    df_between = n_subj - 1
    ms_within = ss_within / df_within
    ms_between = ss_between / df_between

    # Fator corretivo de Bland & Altman (2007): corrige o erro algébrico de 1999
    denom_c = ((n_total * n_total) - sum_m2) / (df_between * n_total)
    var_between = max(0.0, (ms_between - ms_within) / denom_c)
    var_total = var_between + ms_within
    sd_total = math.sqrt(var_total)

    # Variância da média das diferenças com medidas repetidas (agrupamento por sujeito)
    var_bias = (sum_m2 * var_between + n_total * ms_within) / (n_total * n_total)
    t_bias = t_critical_95(df_between)
    half_bias_ci = t_bias * math.sqrt(max(0.0, var_bias))
    bias_ci = (bias - half_bias_ci, bias + half_bias_ci)

    loa_lower = bias - 1.96 * sd_total
    loa_upper = bias + 1.96 * sd_total

    loa_lower_ci, loa_upper_ci = _zou_2013_loa_ci(
        bias=bias,
        var_bias=var_bias,
        sd_total=sd_total,
        var_between=var_between,
        ms_within=ms_within,
        df_between=float(df_between),
        df_within=float(df_within),
        denom_c=denom_c,
    )

    return AgreementResult(
        n_subjects=n_subj,
        n_pairs=n_total,
        mae=round(mae, 4),
        rmse=round(rmse, 4),
        bias=round(bias, 4),
        bias_ci_95=(round(bias_ci[0], 4), round(bias_ci[1], 4)),
        sd_total=round(sd_total, 4),
        loa_lower=round(loa_lower, 4),
        loa_upper=round(loa_upper, 4),
        loa_lower_ci_95=(round(loa_lower_ci[0], 4), round(loa_lower_ci[1], 4)),
        loa_upper_ci_95=(round(loa_upper_ci[0], 4), round(loa_upper_ci[1], 4)),
    )


@dataclass(frozen=True)
class RepeatabilityResult:
    n_subjects: int
    n_trials: int
    tem_sem: float
    t_used: float
    mdc_95: float
    icc_2_1: float
    icc_2_1_ci_95: Optional[tuple[float, float]]
    note: str


def _icc_2_1_ci_95(
    ms_r: float,
    ms_c: float,
    ms_e: float,
    n: int,
    k: int,
    alpha: float = 0.05,
) -> Optional[tuple[float, float]]:
    """Calcula IC 95% de ICC(2,1) (McGraw & Wong, 1996, Psychol Methods 1:30–46).

    Requer `scipy.stats.f`. Se indisponível ou se `ms_e == 0`, retorna `None`.
    """
    if _scipy_f is None or ms_e <= 0.0 or ms_r <= 0.0:
        return None

    fj = ms_c / ms_e
    df1_n = n - 1
    df_e = (n - 1) * (k - 1)

    vn_num = (k - 1) * (n - 1) * ((k * ms_r + n * ms_c - (k + n - 1) * ms_e) ** 2)
    vn_den = (n - 1) * (k * ms_r) ** 2 + (n * ms_c) ** 2 + ((k + n - 1) * ms_e) ** 2
    # Estimador de Satterthwaite (McGraw & Wong 1996, Tabela 7 — Caso A,1)
    icc_est = (ms_r - ms_e) / (ms_r + (k - 1) * ms_e + (k * (ms_c - ms_e)) / n)
    v_num = (n - 1) * (k - 1) * ((k * icc_est * fj + n * (1.0 + (k - 1) * icc_est) - k * icc_est) ** 2)
    v_den = (n - 1) * (k * icc_est * fj) ** 2 + (n * (1.0 + (k - 1) * icc_est) - k * icc_est) ** 2
    if v_den <= 0.0 or v_num <= 0.0:
        # Fallback seguro caso parâmetros fiquem degenerados
        _ = vn_num, vn_den
        return None

    v = v_num / v_den
    fl = float(_scipy_f.ppf(1.0 - alpha / 2.0, df1_n, v))
    fu = float(_scipy_f.ppf(1.0 - alpha / 2.0, v, df1_n))

    low_num = n * (ms_r - fl * ms_e)
    low_den = fl * (k * ms_c + (k * n - k - n) * ms_e) + n * ms_r
    up_num = n * (fu * ms_r - ms_e)
    up_den = k * ms_c + (k * n - k - n) * ms_e + n * fu * ms_r

    if low_den == 0.0 or up_den == 0.0:
        return None

    lower = max(-1.0, min(1.0, low_num / low_den))
    upper = max(-1.0, min(1.0, up_num / up_den))
    if lower > upper:
        lower, upper = upper, lower
    return (round(lower, 4), round(upper, 4))


def compute_repeatability_matrix(
    trials_by_subject: Sequence[Sequence[float]],
) -> RepeatabilityResult:
    """Calcula ICC(2,1) (+ IC 95% se SciPy estiver instalado), TEM/SEM e MDC₉₅."""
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
    icc_ci = _icc_2_1_ci_95(ms_r, ms_c, ms_e, n, k)

    # TEM / SEM intra-sujeito (raiz do quadrado médio residual)
    tem_sem = math.sqrt(ms_e)
    df = (n - 1) * (k - 1)
    t_val = t_critical_95(df)
    mdc_95 = t_val * math.sqrt(2.0) * tem_sem

    note_parts = [
        "Amostra pequena: usando t de Student conservador (Hopkins, 2000)."
        if n < 30
        else "Amostra grande (n >= 30)."
    ]
    if icc_ci is None:
        note_parts.append("IC 95% de ICC(2,1) indisponível (instale scipy ou verifique MS_e > 0).")

    return RepeatabilityResult(
        n_subjects=n,
        n_trials=k,
        tem_sem=round(tem_sem, 4),
        t_used=round(t_val, 3),
        mdc_95=round(mdc_95, 4),
        icc_2_1=round(icc_2_1, 4),
        icc_2_1_ci_95=icc_ci,
        note=" ".join(note_parts),
    )


if __name__ == "__main__":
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
        [(54.8, 56.0), (55.4, 55.8)],
        [(67.0, 65.5), (66.5, 65.9), (67.3, 66.0)],
        [(58.5, 58.0), (59.0, 58.1), (58.2, 57.9)],
        [(63.9, 62.7), (64.2, 63.0), (63.5, 62.9)],
        [(51.7, 52.2), (52.1, 52.5)],
    ]
    agr = compute_agreement_repeated(synth_pairs)
    print("Agreement (synthetic):", agr)
