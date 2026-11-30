"""Painel de investimentos em Educação em Tempo Integral (Novo PAC · MEC).

Rode localmente com:  streamlit run app.py
"""
import html

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import dados as d

st.set_page_config(
    page_title="Investimentos em Educação em Tempo Integral",
    page_icon="🏫",
    layout="wide",
)

# ---------------------------------------------------------------- cores e estilo
VERDE_9 = "#0b4a30"
VERDE_7 = "#137a4b"
VERDE_5 = "#22a06b"
VERDE_1 = "#e3f4ea"
AMBAR = "#e3a33b"
MEDALHAS = ["#d9a228", "#a3adb6", "#c98a5a"]
TEXTO_2 = "#5f6b66"
FONTE = "Inter, 'Segoe UI', system-ui, sans-serif"

st.markdown(
    f"""
<style>
.block-container {{padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1400px;}}
.eti-hero {{
  border-radius: 18px; padding: 28px 32px; margin-bottom: 8px;
  background: linear-gradient(135deg, rgba(19,122,75,.16) 0%, rgba(34,160,107,.06) 55%, rgba(255,255,255,0) 100%);
  border: 1px solid rgba(19,122,75,.22);
}}
.eti-badge {{
  display:inline-flex; align-items:center; gap:6px; font-size:12px; font-weight:600; color:{VERDE_7};
  background: rgba(34,160,107,.12); border:1px solid rgba(34,160,107,.3); padding:3px 10px; border-radius:999px; margin-bottom:10px;
}}
.eti-badge::before {{content:""; width:7px; height:7px; border-radius:50%; background:{VERDE_5};}}
.eti-hero h1 {{font-size: 2.1rem; line-height:1.15; margin: 0 0 10px; font-weight: 600;}}
.eti-hero p {{margin:0; font-size: 1rem; line-height:1.6; opacity:.85; max-width: 80ch;}}
.eti-hero b {{font-weight:600; opacity:1;}}
.eti-kpi {{
  position:relative; overflow:hidden; border-radius:14px; padding:16px 18px 14px 20px; height:100%;
  border:1px solid rgba(128,128,128,.22); background: rgba(128,128,128,.04);
}}
.eti-kpi::before {{content:""; position:absolute; left:0; top:0; bottom:0; width:4px; background:{VERDE_5};}}
.eti-kpi.ambar::before {{background:{AMBAR};}}
.eti-kpi .l {{font-size:11.5px; text-transform:uppercase; letter-spacing:.05em; opacity:.7;}}
.eti-kpi .v {{font-size:1.7rem; font-weight:600; margin:6px 0 4px; white-space:nowrap; font-variant-numeric: tabular-nums;}}
.eti-kpi .s {{font-size:12.5px; opacity:.75;}}
.eti-prog {{height:6px; border-radius:99px; background:rgba(34,160,107,.15); margin-top:8px; overflow:hidden;}}
.eti-prog > div {{height:100%; border-radius:99px; background:linear-gradient(90deg,{VERDE_5},{VERDE_7});}}
.eti-sub {{font-size:13px; opacity:.7; margin:-6px 0 8px;}}
.eti-top {{display:flex; align-items:center; gap:10px; margin:10px 0;}}
.eti-medal {{width:26px; height:26px; border-radius:50%; display:flex; align-items:center; justify-content:center; color:#fff; font-weight:700; font-size:12px;}}
.eti-top .uf {{font-weight:700; line-height:1.1;}}
.eti-top .val {{font-size:12.5px; opacity:.7;}}
div[data-testid="stVerticalBlockBorderWrapper"] {{border-radius:14px;}}
</style>
""",
    unsafe_allow_html=True,
)


# ---------------------------------------------------------------- dados
@st.cache_data
def carregar() -> pd.DataFrame:
    return d.carregar()


base = carregar()

# Clique no mapa: aplica a UF antes de desenhar os filtros
if "_uf_pendente" in st.session_state:
    uf_p = st.session_state.pop("_uf_pendente")
    atual = st.session_state.get("f_uf", [])
    st.session_state["f_uf"] = [] if atual == [uf_p] else [uf_p]

# ---------------------------------------------------------------- filtros (barra lateral)
with st.sidebar:
    st.header("Filtros")
    filtros = {}
    for campo, rotulo in d.DIMENSOES.items():
        opcoes = sorted(base[campo].unique(), key=lambda s: s.lower())
        filtros[campo] = st.multiselect(rotulo, opcoes, key=f"f_{campo}", placeholder="Todos")

    def _limpar():
        for campo in d.DIMENSOES:
            st.session_state[f"f_{campo}"] = []

    st.button("Limpar filtros", on_click=_limpar, use_container_width=True,
              disabled=not any(filtros.values()))
    st.caption("Dica: clique numa UF do mapa para filtrar por ela; clique de novo para limpar.")

sel = d.filtrar(base, filtros)
r = d.resumo(sel)


# ---------------------------------------------------------------- utilidades de gráfico
def layout_base(fig: go.Figure, altura: int, margem_esq: int = 10) -> go.Figure:
    fig.update_layout(
        height=altura,
        margin=dict(l=margem_esq, r=10, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONTE, size=13),
        hoverlabel=dict(font=dict(family=FONTE, size=12)),
        showlegend=False,
    )
    return fig


def barras_h(g: pd.DataFrame, campo: str, destaque: list | None = None) -> go.Figure:
    g = g.iloc[::-1]  # maior no topo
    destaque = destaque or []
    cores = [VERDE_9 if (destaque and v in destaque) else VERDE_5 for v in g[campo]]
    opac = [0.3 if (destaque and v not in destaque) else 1 for v in g[campo]]
    textos = [f"{d.brl(v)} · {d.pct(p)}" for v, p in zip(g["valor"], g["participacao"])]
    custom = list(zip(
        g[campo],
        [d.brl_completo(v) for v in g["valor"]],
        [d.brl_completo(v) for v in g["repasse"]],
        [d.inteiro(v) for v in g["propostas"]],
        [d.pct(v) for v in g["participacao"]],
        [f"{d.inteiro(c)} ({d.pct(p)})" for c, p in zip(g["contratos"], g["pct_contrato"])],
    ))
    fig = go.Figure(go.Bar(
        x=g["valor"], y=g[campo], orientation="h",
        marker=dict(color=cores, opacity=opac, cornerradius=4),
        text=textos, textposition="outside", cliponaxis=False,
        textfont=dict(color=TEXTO_2, size=12),
        customdata=custom,
        hovertemplate=("<b>%{customdata[0]}</b><br>Valor global: %{customdata[1]}"
                       "<br>Repasse MEC: %{customdata[2]}<br>%{customdata[3]} propostas · %{customdata[4]} do total"
                       "<br>Com contrato de obra: %{customdata[5]}<extra></extra>"),
    ))
    fig.update_xaxes(visible=False, range=[0, (g["valor"].max() or 1) * 1.45])
    fig.update_yaxes(ticksuffix="  ", tickfont=dict(size=13))
    return layout_base(fig, 40 + 34 * len(g))


def vazio(msg: str = "Nenhuma proposta com esses filtros."):
    st.info(msg)


def cartao(rotulo: str, valor: str, sub: str, ambar: bool = False, progresso: float | None = None):
    barra = ""
    if progresso is not None:
        barra = f'<div class="eti-prog"><div style="width:{progresso * 100:.1f}%"></div></div>'
    st.markdown(
        f'<div class="eti-kpi{" ambar" if ambar else ""}"><div class="l">{rotulo}</div>'
        f'<div class="v">{valor}</div><div class="s">{sub}</div>{barra}</div>',
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------- cabeçalho
st.markdown(
    f"""
<div class="eti-hero">
  <div class="eti-badge">Novo PAC · Ministério da Educação</div>
  <h1>Investimentos em Educação em Tempo Integral</h1>
  <p>Com os filtros atuais, estão previstos <b>{d.brl(r['valor_global'])}</b> em <b>{d.inteiro(r['propostas'])}</b>
  propostas de escolas e creches em tempo integral, em <b>{d.inteiro(r['municipios'])}</b> municípios de
  <b>{d.inteiro(r['ufs'])}</b> UFs. O repasse do MEC cobre <b>{d.pct(r['pct_repasse'])}</b> do valor, e
  <b>{d.pct(r['pct_contrato'])}</b> das propostas já têm contrato de obra assinado.</p>
</div>
""",
    unsafe_allow_html=True,
)

ativos = [f"{d.DIMENSOES[k]}: {', '.join(v)}" for k, v in filtros.items() if v]
st.caption("Filtros ativos — " + " · ".join(ativos) if ativos else "Sem filtros: todas as propostas.")

if sel.empty:
    vazio()
    st.stop()

# ---------------------------------------------------------------- indicadores
k = st.columns(6)
with k[0]:
    cartao("Valor global", d.brl(r["valor_global"]), f"contrapartida dos entes: <b>{d.brl(r['contrapartida'])}</b>")
with k[1]:
    cartao("Repasse do MEC", d.brl(r["valor_repasse"]), f"<b>{d.pct(r['pct_repasse'])}</b> do valor global")
with k[2]:
    cartao("Propostas pactuadas", d.inteiro(r["propostas"]), f"média de <b>{d.brl(r['valor_medio'])}</b> por proposta")
with k[3]:
    cartao("Com contrato de obra", d.inteiro(r["com_contrato"]), f"<b>{d.pct(r['pct_contrato'])}</b> das propostas",
           ambar=True, progresso=r["pct_contrato"])
with k[4]:
    cartao("Municípios proponentes", d.inteiro(r["municipios"]), f"em <b>{d.inteiro(r['ufs'])}</b> UFs")
with k[5]:
    cartao("Salas de aula previstas", d.inteiro(r["salas"]), "só escolas padrão FNDE de 5, 9 e 13 salas")

st.write("")

# ---------------------------------------------------------------- mapa por UF + região + situação
METRICAS = {
    "Propostas": ("propostas", d.inteiro),
    "Valor global": ("valor", d.brl),
    "Com contrato": ("contratos", d.inteiro),
    "% com contrato": ("pct_contrato", d.pct),
}


def fig_mapa(por_uf: pd.DataFrame, chave: str, fmt, ufs_sel: list) -> go.Figure:
    linhas = {u: row for u, row in por_uf.set_index("uf").iterrows()}
    vmax = max([linhas[u][chave] for u in d.POSICOES_UF if u in linhas] or [1]) or 1
    xs, ys, cores, textos, cor_txt, bordas, custom = [], [], [], [], [], [], []
    for uf, (x, y) in d.POSICOES_UF.items():
        row = linhas.get(uf)
        v = float(row[chave]) if row is not None else 0.0
        t = (v / vmax) if row is not None else 0.0
        xs.append(x)
        ys.append(y)
        cores.append(t)
        rot = fmt(v).replace("R$ ", "") if row is not None else "—"
        textos.append(f"<b>{uf}</b><br><span style='font-size:10px'>{rot}</span>")
        cor_txt.append("#ffffff" if t > 0.45 else "#1d2b24")
        bordas.append(3 if uf in ufs_sel else 0)
        if row is not None:
            custom.append([uf, f"{d.inteiro(row['propostas'])} propostas", d.brl_completo(row["valor"]),
                           f"{d.inteiro(row['contratos'])} ({d.pct(row['pct_contrato'])})", d.pct(row["participacao"])])
        else:
            custom.append([uf, "Sem propostas", "—", "—", "—"])
    fig = go.Figure(go.Scatter(
        x=xs, y=ys, mode="markers+text",
        marker=dict(
            symbol="square", size=54, color=cores, cmin=0, cmax=1,
            colorscale=[[0, VERDE_1], [0.5, VERDE_5], [1, VERDE_9]],
            line=dict(width=bordas, color=AMBAR),
        ),
        text=textos, textfont=dict(color=cor_txt, size=13, family=FONTE),
        customdata=custom,
        hovertemplate=("<b>%{customdata[0]}</b> · %{customdata[1]}<br>Valor global: %{customdata[2]}"
                       "<br>Com contrato de obra: %{customdata[3]}<br>%{customdata[4]} do valor total<extra></extra>"),
    ))
    fig.update_xaxes(visible=False, range=[-0.6, 6.6], fixedrange=True)
    fig.update_yaxes(visible=False, range=[7.6, -0.6], fixedrange=True, scaleanchor="x", scaleratio=1)
    return layout_base(fig, 560)


c_mapa, c_dir = st.columns([1.25, 1], gap="medium")

with c_mapa:
    with st.container(border=True):
        st.subheader("Mapa por UF")
        st.markdown('<div class="eti-sub">Clique numa UF para filtrar. Cores do mais claro (menor) ao mais escuro (maior).</div>',
                    unsafe_allow_html=True)
        met_nome = st.segmented_control("Indicador do mapa", list(METRICAS), default="Propostas",
                                        key="met_mapa", label_visibility="collapsed") or "Propostas"
        chave, fmt = METRICAS[met_nome]
        por_uf = d.agrupar(d.filtrar(base, filtros, ignorar="uf"), "uf")
        m1, m2 = st.columns([4, 1.2])
        with m1:
            ev = st.plotly_chart(
                fig_mapa(por_uf, chave, fmt, filtros["uf"]),
                use_container_width=True, on_select="rerun", selection_mode="points",
                key="mapa_uf", config={"displayModeBar": False},
            )
        with m2:
            st.markdown("**Destaques**")
            top = por_uf[por_uf["uf"].isin(d.POSICOES_UF)].sort_values(chave, ascending=False).head(3)
            for i, (_, row) in enumerate(top.iterrows()):
                st.markdown(
                    f'<div class="eti-top"><div class="eti-medal" style="background:{MEDALHAS[i]}">{i + 1}</div>'
                    f'<div><div class="uf">{html.escape(row["uf"])}</div><div class="val">{fmt(row[chave])}</div></div></div>',
                    unsafe_allow_html=True,
                )
        pontos = ev.selection.points if ev and ev.selection else []
        if pontos:
            p0 = pontos[0]
            cd = p0.get("customdata")
            if cd:
                uf_clicada = cd[0]
            else:
                idx = p0.get("point_index", p0.get("point_number"))
                uf_clicada = list(d.POSICOES_UF)[idx] if isinstance(idx, int) else None
            if uf_clicada and st.session_state.get("_ultimo_clique") != uf_clicada:
                st.session_state["_ultimo_clique"] = uf_clicada
                st.session_state["_uf_pendente"] = uf_clicada
                st.rerun()
        else:
            st.session_state["_ultimo_clique"] = None

with c_dir:
    with st.container(border=True):
        st.subheader("Por região")
        st.markdown('<div class="eti-sub">Valor global e participação no total.</div>', unsafe_allow_html=True)
        g_reg = d.agrupar(d.filtrar(base, filtros, ignorar="regiao"), "regiao")
        st.plotly_chart(barras_h(g_reg, "regiao", filtros["regiao"]), use_container_width=True,
                        config={"displayModeBar": False})

    with st.container(border=True):
        st.subheader("Situação da execução")
        st.markdown('<div class="eti-sub">Propostas com contrato de obra já assinado pelo proponente.</div>',
                    unsafe_allow_html=True)
        com = sel[sel["com_contrato"]]
        sem = sel[~sel["com_contrato"]]
        fig = go.Figure(go.Pie(
            labels=["Com contrato de obra", "Sem contrato de obra"],
            values=[len(com), len(sem)], hole=0.64, sort=False,
            marker=dict(colors=[VERDE_5, AMBAR], line=dict(color="white", width=2)),
            textinfo="none",
            customdata=[[d.brl_completo(com["valor_global"].sum())], [d.brl_completo(sem["valor_global"].sum())]],
            hovertemplate="<b>%{label}</b><br>%{value} propostas (%{percent})<br>Valor global: %{customdata[0]}<extra></extra>",
        ))
        fig.add_annotation(text=f"<b>{d.pct(r['pct_contrato'])}</b><br><span style='font-size:12px'>com contrato</span>",
                           showarrow=False, font=dict(size=22, family=FONTE))
        layout_base(fig, 250)
        fig.update_layout(showlegend=True, legend=dict(orientation="v", x=1.02, y=0.5))
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

# ---------------------------------------------------------------- evolução
with st.container(border=True):
    st.subheader("Evolução dos investimentos")
    st.markdown('<div class="eti-sub">Por ano: no ano (barras) e total acumulado (linha). Pactuações seguem o ano '
                'da proposta; contratos de obra, o ano do contrato.</div>', unsafe_allow_html=True)
    e1, e2, _ = st.columns([1.2, 1, 2])
    with e1:
        etapa = st.segmented_control("Etapa", ["Contratos de obra", "Pactuações"], default="Contratos de obra",
                                     key="evo_etapa") or "Contratos de obra"
    with e2:
        medida = st.segmented_control("Medida", ["Valor (R$)", "Quantidade"], default="Valor (R$)",
                                      key="evo_medida") or "Valor (R$)"
    ev_df = d.evolucao(sel)
    pre = "contr" if etapa == "Contratos de obra" else "pact"
    met = "valor" if medida == "Valor (R$)" else "qtd"
    k_ano, k_ac = f"{pre}_{met}", f"{pre}_{met}_acum"
    fmt_e = d.brl if met == "valor" else d.inteiro
    if ev_df.empty:
        vazio()
    else:
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=ev_df["ano"], y=ev_df[k_ac], name="Acumulado", mode="lines+markers",
            line=dict(color=AMBAR, width=3), marker=dict(size=9, color="white", line=dict(color=AMBAR, width=2.5)),
            fill="tozeroy", fillcolor="rgba(227,163,59,0.14)",
            customdata=[fmt_e(v) for v in ev_df[k_ac]],
            hovertemplate="%{x} · acumulado: <b>%{customdata}</b><extra></extra>",
        ))
        fig.add_trace(go.Bar(
            x=ev_df["ano"], y=ev_df[k_ano], name="No ano",
            marker=dict(color=VERDE_5, cornerradius=4), width=0.45,
            text=[fmt_e(v) if v else "" for v in ev_df[k_ano]], textposition="outside", cliponaxis=False,
            textfont=dict(color=TEXTO_2),
            customdata=[fmt_e(v) for v in ev_df[k_ano]],
            hovertemplate="%{x} · no ano: <b>%{customdata}</b><extra></extra>",
        ))
        ymax = float(max(ev_df[k_ac].max(), ev_df[k_ano].max()) or 1)
        ticks = [ymax * i / 4 for i in range(5)]
        fig.update_yaxes(range=[0, ymax * 1.12], tickvals=ticks, ticktext=[fmt_e(t) for t in ticks],
                         gridcolor="rgba(128,128,128,.18)", griddash="dot", zeroline=False)
        fig.update_xaxes(type="category", showgrid=False)
        layout_base(fig, 340)
        fig.update_layout(showlegend=True, legend=dict(orientation="h", y=1.1, x=0), barmode="overlay")
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    st.caption(f"{d.inteiro(r['sem_data'])} propostas têm contrato sem ano identificável no número e "
               f"{d.inteiro(r['sem_contrato'])} ainda não têm contrato; elas ficam fora da série de contratos.")

# ---------------------------------------------------------------- modelo + municípios
c1, c2 = st.columns(2, gap="medium")
with c1:
    with st.container(border=True):
        st.subheader("Por modelo de projeto")
        st.markdown('<div class="eti-sub">Padrões FNDE de escola, creches Tipo 1 e 2 e projetos próprios.</div>',
                    unsafe_allow_html=True)
        g = d.agrupar(d.filtrar(base, filtros, ignorar="modelo"), "modelo")
        st.plotly_chart(barras_h(g, "modelo", filtros["modelo"]), use_container_width=True,
                        config={"displayModeBar": False})
with c2:
    with st.container(border=True):
        st.subheader("10 maiores municípios proponentes")
        st.markdown('<div class="eti-sub">Soma do valor global das propostas de cada proponente.</div>',
                    unsafe_allow_html=True)
        g = d.agrupar(sel.assign(local=sel["municipio"] + "/" + sel["uf"]), "local").head(10)
        st.plotly_chart(barras_h(g, "local"), use_container_width=True, config={"displayModeBar": False})

c1, c2, c3 = st.columns(3, gap="medium")
for col, campo, titulo, cruzado in (
    (c1, "eixo", "Por eixo", True),
    (c2, "esfera", "Por esfera do proponente", True),
    (c3, "tipo", "Por tipo de intervenção", False),
):
    with col:
        with st.container(border=True):
            st.subheader(titulo)
            g = d.agrupar(d.filtrar(base, filtros, ignorar=campo) if cruzado else sel, campo)
            st.plotly_chart(barras_h(g, campo, filtros.get(campo)), use_container_width=True,
                            config={"displayModeBar": False})

# ---------------------------------------------------------------- tabela
with st.container(border=True):
    t1, t2 = st.columns([2, 1])
    with t1:
        st.subheader("Propostas")
        st.markdown('<div class="eti-sub">Ordenadas pelo valor global. “Ficha” abre a proposta no Transferegov.</div>',
                    unsafe_allow_html=True)
    with t2:
        busca = st.text_input("Buscar", placeholder="Buscar município ou objeto…", label_visibility="collapsed")
    tab = sel.copy()
    if busca.strip():
        q = busca.strip().lower()
        alvo = (tab["municipio"] + " " + tab["uf"] + " " + tab["objeto"] + " " + tab["proposta"]).str.lower()
        tab = tab[alvo.str.contains(q, regex=False)]
    tab = tab.sort_values("valor_global", ascending=False)
    st.dataframe(
        tab[["municipio", "uf", "modelo", "esfera", "valor_global", "valor_repasse", "ano_contrato",
             "proposta", "link", "objeto"]],
        hide_index=True, use_container_width=True, height=460,
        column_config={
            "municipio": "Município",
            "uf": st.column_config.TextColumn("UF", width="small"),
            "modelo": "Modelo",
            "esfera": "Esfera",
            "valor_global": st.column_config.NumberColumn("Valor global", format="R$ %.2f"),
            "valor_repasse": st.column_config.NumberColumn("Repasse", format="R$ %.2f"),
            "ano_contrato": "Contrato",
            "proposta": "Proposta",
            "link": st.column_config.LinkColumn("Ficha", display_text="Abrir"),
            "objeto": st.column_config.TextColumn("Objeto", width="large"),
        },
    )
    st.caption(f"{d.inteiro(len(tab))} de {d.inteiro(r['propostas'])} propostas")
    st.download_button(
        "Baixar propostas filtradas (CSV)",
        tab.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
        file_name="propostas_tempo_integral_filtradas.csv", mime="text/csv",
    )

# ---------------------------------------------------------------- metodologia
with st.expander("Como as propostas foram selecionadas e classificadas"):
    st.markdown(
        """
- **Fonte:** planilha de propostas do Ministério da Educação no Transferegov. A planilha repete cada proposta em
  várias linhas (uma por contrato); aqui cada proposta é contada uma única vez, com seu valor global e de repasse.
- **Seleção:** propostas de programas “Escolas em Tempo Integral” (Novo PAC), creches cujo objeto declara
  atendimento em tempo integral e ações de formação cujo objeto menciona educação ou tempo integral.
- **Contrato de obra:** todas as propostas já têm termo de compromisso ou convênio formalizado. “Com contrato de obra”
  indica que o proponente já registrou ao menos um contrato de execução.
- **Datas:** a planilha não traz datas. O ano da pactuação vem do número da proposta, e o ano do contrato vem do
  número do contrato (ex.: “013/2025”); quando o número não traz o ano, o contrato fica fora da série anual.
- **Classificação:** tipo de intervenção, modelo de projeto e salas de aula foram lidos do texto do objeto.
  Salas de aula somam apenas os modelos padrão FNDE de 5, 9 e 13 salas.
- **UF e município:** a UF foi extraída do texto do objeto ou deduzida pelo município (a planilha não tem coluna de UF);
  casos sem identificação aparecem como “N/I”. O município é o do proponente: em propostas estaduais aparece a capital.
- **Valores:** valor global = repasse federal + contrapartida. São os valores pactuados, não os efetivamente pagos.
"""
    )
