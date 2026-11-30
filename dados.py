"""Leitura, filtros e agregações do painel de Educação em Tempo Integral."""
from pathlib import Path

import pandas as pd

ARQUIVO = Path(__file__).parent / "dados" / "propostas_tempo_integral.csv"

DIMENSOES = {
    "eixo": "Eixo",
    "regiao": "Região",
    "uf": "UF",
    "modelo": "Modelo de projeto",
    "esfera": "Esfera do proponente",
    "ano": "Ano da proposta",
    "ano_contrato": "Ano do contrato de obra",
}

# Posição de cada UF no mapa em mosaico (coluna, linha)
POSICOES_UF = {
    "RR": (1, 0), "AP": (3, 0),
    "AM": (1, 1), "PA": (2, 1), "MA": (3, 1), "CE": (4, 1), "RN": (5, 1),
    "AC": (0, 2), "RO": (1, 2), "MT": (2, 2), "TO": (3, 2), "PI": (4, 2), "PE": (5, 2), "PB": (6, 2),
    "MS": (2, 3), "GO": (3, 3), "DF": (4, 3), "BA": (5, 3), "AL": (6, 3),
    "SP": (3, 4), "MG": (4, 4), "ES": (5, 4), "SE": (6, 4),
    "PR": (3, 5), "RJ": (4, 5),
    "SC": (3.5, 6),
    "RS": (3.5, 7),
}


def carregar(caminho=ARQUIVO) -> pd.DataFrame:
    df = pd.read_csv(
        caminho,
        dtype={"proposta": str, "instrumento": str, "ano": str, "ano_contrato": str, "uf": str},
        keep_default_na=False,
    )
    for c in ("valor_global", "valor_repasse", "contrapartida"):
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0.0)
    df["salas"] = pd.to_numeric(df["salas"], errors="coerce").fillna(0).astype(int)
    df["com_contrato"] = df["com_contrato"].astype(str).str.lower().isin(["true", "1", "sim"])
    return df


def filtrar(df: pd.DataFrame, filtros: dict, ignorar: str | None = None) -> pd.DataFrame:
    """Aplica os filtros {dimensão: [valores]}; lista vazia = todos."""
    mask = pd.Series(True, index=df.index)
    for campo, valores in filtros.items():
        if campo == ignorar or not valores:
            continue
        mask &= df[campo].isin(valores)
    return df[mask]


def agrupar(df: pd.DataFrame, campo: str) -> pd.DataFrame:
    if df.empty:
        return pd.DataFrame(columns=[campo, "valor", "repasse", "propostas", "contratos", "pct_contrato", "participacao"])
    g = df.groupby(campo).agg(
        valor=("valor_global", "sum"),
        repasse=("valor_repasse", "sum"),
        propostas=("proposta", "count"),
        contratos=("com_contrato", "sum"),
    ).reset_index()
    total = g["valor"].sum()
    g["pct_contrato"] = g["contratos"] / g["propostas"]
    g["participacao"] = g["valor"] / total if total else 0.0
    return g.sort_values("valor", ascending=False).reset_index(drop=True)


def resumo(df: pd.DataFrame) -> dict:
    n = len(df)
    vg = float(df["valor_global"].sum())
    vr = float(df["valor_repasse"].sum())
    cc = int(df["com_contrato"].sum())
    return {
        "valor_global": vg,
        "valor_repasse": vr,
        "contrapartida": vg - vr,
        "propostas": n,
        "municipios": df[["municipio", "uf"]].drop_duplicates().shape[0],
        "ufs": df.loc[df["uf"] != "N/I", "uf"].nunique(),
        "valor_medio": vg / n if n else 0.0,
        "pct_repasse": vr / vg if vg else 0.0,
        "com_contrato": cc,
        "pct_contrato": cc / n if n else 0.0,
        "sem_contrato": n - cc,
        "sem_data": int((df["ano_contrato"] == "Sem data").sum()),
        "salas": int(df["salas"].sum()),
    }


def evolucao(df: pd.DataFrame) -> pd.DataFrame:
    """Pactuações (ano da proposta) e contratos de obra (ano do contrato), por ano, com acumulado."""
    anos = sorted(
        {a for a in df["ano"] if a.isdigit() and len(a) == 4}
        | {a for a in df["ano_contrato"] if a.isdigit() and len(a) == 4}
    )
    linhas = []
    for ano in anos:
        p = df[df["ano"] == ano]
        c = df[df["ano_contrato"] == ano]
        linhas.append({
            "ano": ano,
            "pact_valor": p["valor_global"].sum(), "pact_qtd": len(p),
            "contr_valor": c["valor_global"].sum(), "contr_qtd": len(c),
        })
    ev = pd.DataFrame(linhas, columns=["ano", "pact_valor", "pact_qtd", "contr_valor", "contr_qtd"])
    for c in ("pact_valor", "pact_qtd", "contr_valor", "contr_qtd"):
        ev[c + "_acum"] = ev[c].cumsum()
    return ev


# ---------- formatação pt-BR ----------
def _num(v: float, casas: int) -> str:
    s = f"{v:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def brl(v: float) -> str:
    a = abs(v)
    if a >= 1e9:
        return f"R$ {_num(v / 1e9, 2)} bi"
    if a >= 1e6:
        return f"R$ {_num(v / 1e6, 1)} mi"
    if a >= 1e3:
        return f"R$ {_num(v / 1e3, 0)} mil"
    return f"R$ {_num(v, 0)}"


def brl_completo(v: float) -> str:
    return f"R$ {_num(v, 2)}"


def pct(v: float) -> str:
    return f"{_num(v * 100, 1)}%"


def inteiro(v: float) -> str:
    return _num(round(v), 0)
