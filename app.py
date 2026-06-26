from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


COLUNAS = [
    "nome",
    "fonte",
    "area",
    "linhas",
    "colunas",
    "tipos_dados",
    "valores_ausentes",
    "perc_ausentes",
    "duplicatas",
    "outliers",
    "inconsistencia_formato",
    "desbalanceamento_classes",
    "nivel_documentacao",
    "metadados",
]

PROBLEMAS = [
    "valores_ausentes",
    "duplicatas",
    "outliers",
    "inconsistencia_formato",
    "desbalanceamento_classes",
]

PROBLEMAS_LABELS = {
    "valores_ausentes": "Valores ausentes",
    "duplicatas": "Duplicatas",
    "outliers": "Outliers",
    "inconsistencia_formato": "Inconsistencia de formato",
    "desbalanceamento_classes": "Desbalanceamento de classes",
}

CORES = {
    "azul": "#2563eb",
    "verde": "#16a34a",
    "laranja": "#f97316",
    "vermelho": "#dc2626",
    "roxo": "#7c3aed",
    "cinza": "#64748b",
    "ciano": "#06b6d4",
    "rosa": "#ec4899",
}
PALETA = list(CORES.values())


def dados_exemplo() -> pd.DataFrame:
    return pd.DataFrame(
        [
            ["Heart Disease UCI", "UCI", "saude", 303, 14, "misto", "sim", 1.2, "nao", "sim", "nao", "sim", "bom", "sim"],
            ["Credit Card Fraud", "Kaggle", "financas", 284807, 31, "numerico", "nao", 0.0, "nao", "sim", "nao", "sim", "parcial", "sim"],
            ["SMS Spam Collection", "UCI", "NLP", 5574, 2, "texto", "nao", 0.0, "sim", "nao", "nao", "sim", "bom", "sim"],
            ["Titanic", "Kaggle", "educacao", 891, 12, "misto", "sim", 9.9, "nao", "nao", "sim", "sim", "parcial", "nao"],
            ["Iris", "UCI", "biologia", 150, 5, "numerico", "nao", 0.0, "nao", "nao", "nao", "nao", "bom", "sim"],
            ["Customer Churn", "Kaggle", "negocios", 7043, 21, "misto", "sim", 0.4, "sim", "nao", "sim", "sim", "ausente", "nao"],
            ["News Category", "Kaggle", "NLP", 210000, 6, "texto", "nao", 0.0, "sim", "nao", "nao", "sim", "parcial", "sim"],
            ["Wine Quality", "UCI", "alimentos", 6497, 13, "numerico", "nao", 0.0, "nao", "sim", "nao", "nao", "bom", "sim"],
            ["Loan Approval", "Kaggle", "financas", 614, 13, "misto", "sim", 3.6, "nao", "nao", "sim", "sim", "ausente", "nao"],
            ["Adult Income", "UCI", "demografia", 48842, 15, "misto", "sim", 0.8, "sim", "sim", "nao", "sim", "parcial", "sim"],
        ],
        columns=COLUNAS,
    )


def normalizar(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    faltantes = [col for col in COLUNAS if col not in df.columns]
    if faltantes:
        st.error("Colunas obrigatorias ausentes: " + ", ".join(faltantes))
        return dados_exemplo()

    df = df[COLUNAS]
    for col in ["linhas", "colunas", "perc_ausentes"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].astype(str).str.strip()
    for col in ["fonte", "area", "tipos_dados", "nivel_documentacao", "metadados", *PROBLEMAS]:
        df[col] = df[col].str.lower()
    return df


def carregar_dados() -> pd.DataFrame:
    arquivo = st.file_uploader("Carregue uma matriz de auditoria (.csv ou .xlsx)", type=["csv", "xlsx"])
    if arquivo:
        if arquivo.name.lower().endswith(".csv"):
            return normalizar(pd.read_csv(arquivo))
        return normalizar(pd.read_excel(arquivo))

    matriz = Path("data/audit_matrix.csv")
    if matriz.exists():
        st.info("Usando a matriz local gerada em data/audit_matrix.csv.")
        return normalizar(pd.read_csv(matriz))

    st.info("Nenhum arquivo carregado. Usando dataset ficticio para demonstracao.")
    return normalizar(dados_exemplo())


def tem_problema(serie: pd.Series) -> pd.Series:
    return serie.str.lower().isin(["sim"])


def dataset_com_problema(df: pd.DataFrame) -> pd.Series:
    problemas = [tem_problema(df[col]) for col in PROBLEMAS[:-1]]
    problemas.append(df["desbalanceamento_classes"].eq("sim"))
    return pd.concat(problemas, axis=1).any(axis=1)


# ---------------------------------------------------------------------------
# Score de qualidade (0-10)
# ---------------------------------------------------------------------------

def calcular_score(df: pd.DataFrame) -> pd.Series:
    """Calcula score de qualidade para cada dataset (0 a 10)."""
    score = pd.Series(10.0, index=df.index)
    score -= tem_problema(df["valores_ausentes"]).astype(float) * 2.0
    score -= tem_problema(df["duplicatas"]).astype(float) * 2.0
    score -= tem_problema(df["outliers"]).astype(float) * 2.0
    score -= tem_problema(df["inconsistencia_formato"]).astype(float) * 1.5
    score -= df["desbalanceamento_classes"].eq("sim").astype(float) * 1.0
    score -= df["nivel_documentacao"].eq("ausente").astype(float) * 1.0
    score -= df["nivel_documentacao"].eq("parcial").astype(float) * 0.5
    score -= df["metadados"].eq("nao").astype(float) * 0.5
    return score.clip(0, 10)


def cor_score(score: float) -> str:
    """Retorna cor baseada no score."""
    if score >= 8:
        return CORES["verde"]
    if score >= 5:
        return CORES["laranja"]
    return CORES["vermelho"]


# ---------------------------------------------------------------------------
# Seção: Visão Geral
# ---------------------------------------------------------------------------

def visao_geral(df: pd.DataFrame) -> None:
    total = len(df)
    df_score = calcular_score(df)
    media_score = df_score.mean()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total de datasets", total)
    c2.metric("% com problema de qualidade", f"{dataset_com_problema(df).mean() * 100:.1f}%")
    c3.metric("Score medio de qualidade", f"{media_score:.1f} / 10")
    c4.metric("% com metadados ausentes", f"{df['metadados'].eq('nao').mean() * 100:.1f}%")

    st.markdown("---")

    c1, c2 = st.columns(2)

    # Distribuição por fonte
    fonte = df["fonte"].value_counts().reset_index()
    fonte.columns = ["fonte", "datasets"]
    c1.plotly_chart(
        px.bar(fonte, x="fonte", y="datasets", color="fonte",
               color_discrete_sequence=PALETA, title="Distribuicao por fonte"),
        use_container_width=True,
    )

    # Distribuição por área
    area = df["area"].value_counts().reset_index()
    area.columns = ["area", "datasets"]
    c2.plotly_chart(
        px.pie(area, names="area", values="datasets",
               color_discrete_sequence=PALETA, title="Distribuicao por area"),
        use_container_width=True,
    )

    # Treemap: tamanho visual = linhas × colunas, cor = score
    st.subheader("Treemap: Tamanho e qualidade por area")
    df_treemap = df[df["linhas"] > 0].copy()
    df_treemap["score"] = calcular_score(df_treemap)
    df_treemap["tamanho"] = df_treemap["linhas"] * df_treemap["colunas"]
    df_treemap["tamanho"] = df_treemap["tamanho"].clip(lower=1)
    df_treemap["label"] = df_treemap["nome"].str[:30]
    fig_treemap = px.treemap(
        df_treemap,
        path=["area", "label"],
        values="tamanho",
        color="score",
        color_continuous_scale=["#dc2626", "#f97316", "#16a34a"],
        range_color=[0, 10],
        title="Datasets por area (tamanho = linhas x colunas, cor = score de qualidade)",
    )
    fig_treemap.update_traces(textinfo="label+value")
    st.plotly_chart(fig_treemap, use_container_width=True)


# ---------------------------------------------------------------------------
# Seção: Problemas de Qualidade
# ---------------------------------------------------------------------------

def problemas_qualidade(df: pd.DataFrame) -> None:
    # Frequência de problemas
    freq = pd.DataFrame(
        {
            "problema": [PROBLEMAS_LABELS[p] for p in PROBLEMAS],
            "datasets": [
                tem_problema(df["valores_ausentes"]).sum(),
                tem_problema(df["duplicatas"]).sum(),
                tem_problema(df["outliers"]).sum(),
                tem_problema(df["inconsistencia_formato"]).sum(),
                df["desbalanceamento_classes"].eq("sim").sum(),
            ],
        }
    ).sort_values("datasets")
    st.plotly_chart(
        px.bar(freq, x="datasets", y="problema", orientation="h", color="problema",
               color_discrete_sequence=PALETA, title="Frequencia de problemas"),
        use_container_width=True,
    )

    c1, c2 = st.columns(2)

    # Scatter: Linhas vs % ausentes
    c1.plotly_chart(
        px.scatter(df, x="linhas", y="perc_ausentes", color="area",
                   hover_name="nome", size="colunas", size_max=20,
                   color_discrete_sequence=PALETA,
                   title="Linhas vs % de valores ausentes (tamanho = num. colunas)"),
        use_container_width=True,
    )

    # Heatmap de co-ocorrência
    matriz = pd.DataFrame(
        {
            "valores_ausentes": tem_problema(df["valores_ausentes"]),
            "duplicatas": tem_problema(df["duplicatas"]),
            "outliers": tem_problema(df["outliers"]),
            "inconsistencia_formato": tem_problema(df["inconsistencia_formato"]),
            "desbalanceamento_classes": df["desbalanceamento_classes"].eq("sim"),
        }
    ).astype(int)
    cooc = matriz.T.dot(matriz)
    c2.plotly_chart(
        go.Figure(
            data=go.Heatmap(
                z=cooc.values, x=cooc.columns, y=cooc.index,
                colorscale="Blues", text=cooc.values,
                texttemplate="%{text}", textfont={"size": 14},
            )
        ).update_layout(title="Co-ocorrencia de problemas"),
        use_container_width=True,
    )

    # Radar chart: perfil de problemas por área
    st.subheader("Perfil de problemas por area")
    areas_validas = [a for a in df["area"].unique() if a not in ("nao classificada", "nao se aplica")]
    if areas_validas:
        radar_data = []
        for area in areas_validas:
            sub = df[df["area"] == area]
            if len(sub) == 0:
                continue
            row = {
                "area": area,
                "Valores ausentes": tem_problema(sub["valores_ausentes"]).mean() * 100,
                "Duplicatas": tem_problema(sub["duplicatas"]).mean() * 100,
                "Outliers": tem_problema(sub["outliers"]).mean() * 100,
                "Inconsistencia": tem_problema(sub["inconsistencia_formato"]).mean() * 100,
                "Desbalanceamento": sub["desbalanceamento_classes"].eq("sim").mean() * 100,
            }
            radar_data.append(row)

        if radar_data:
            categorias = ["Valores ausentes", "Duplicatas", "Outliers", "Inconsistencia", "Desbalanceamento"]
            fig_radar = go.Figure()
            cores_areas = dict(zip(areas_validas, PALETA))
            for row in radar_data:
                valores = [row[c] for c in categorias]
                fig_radar.add_trace(go.Scatterpolar(
                    r=valores + [valores[0]],  # fechar o polígono
                    theta=categorias + [categorias[0]],
                    fill="toself",
                    name=row["area"].capitalize(),
                    line=dict(color=cores_areas.get(row["area"], CORES["cinza"])),
                    opacity=0.7,
                ))
            fig_radar.update_layout(
                polar=dict(radialaxis=dict(visible=True, range=[0, 100], ticksuffix="%")),
                title="% de datasets com cada problema, por area",
                showlegend=True,
            )
            st.plotly_chart(fig_radar, use_container_width=True)


# ---------------------------------------------------------------------------
# Seção: Score e Ranking
# ---------------------------------------------------------------------------

def score_ranking(df: pd.DataFrame) -> None:
    df_rank = df.copy()
    df_rank["score"] = calcular_score(df_rank)

    # KPIs de score
    c1, c2, c3 = st.columns(3)
    c1.metric("Score medio", f"{df_rank['score'].mean():.1f}")
    c2.metric("Score maximo", f"{df_rank['score'].max():.1f}")
    c3.metric("Score minimo", f"{df_rank['score'].min():.1f}")

    st.markdown("---")

    # Distribuição do score
    fig_hist = px.histogram(
        df_rank, x="score", nbins=10, color="area",
        color_discrete_sequence=PALETA,
        title="Distribuicao dos scores de qualidade",
        labels={"score": "Score de qualidade", "count": "Datasets"},
    )
    st.plotly_chart(fig_hist, use_container_width=True)

    c1, c2 = st.columns(2)

    # Top 5 melhores
    top5 = df_rank.nlargest(5, "score")[["nome", "area", "score"]].copy()
    top5["cor"] = top5["score"].apply(cor_score)
    fig_top = px.bar(
        top5, x="score", y="nome", orientation="h",
        color="score", color_continuous_scale=["#f97316", "#16a34a"],
        range_color=[0, 10],
        title="🏆 Top 5 melhores datasets",
    )
    fig_top.update_layout(yaxis=dict(autorange="reversed"))
    c1.plotly_chart(fig_top, use_container_width=True)

    # Top 5 piores
    bottom5 = df_rank.nsmallest(5, "score")[["nome", "area", "score"]].copy()
    fig_bottom = px.bar(
        bottom5, x="score", y="nome", orientation="h",
        color="score", color_continuous_scale=["#dc2626", "#f97316"],
        range_color=[0, 10],
        title="⚠️ Top 5 piores datasets",
    )
    fig_bottom.update_layout(yaxis=dict(autorange="reversed"))
    c2.plotly_chart(fig_bottom, use_container_width=True)

    # Tabela completa com scores
    st.subheader("Todos os datasets por score")
    exibir = df_rank[["nome", "area", "score", "valores_ausentes", "duplicatas",
                       "outliers", "inconsistencia_formato", "desbalanceamento_classes",
                       "nivel_documentacao", "metadados"]].sort_values("score", ascending=False)
    st.dataframe(exibir, use_container_width=True)


# ---------------------------------------------------------------------------
# Seção: Documentação e Metadados
# ---------------------------------------------------------------------------

def documentacao_metadados(df: pd.DataFrame) -> None:
    c1, c2 = st.columns(2)

    # Documentação por fonte
    doc = df.groupby(["fonte", "nivel_documentacao"]).size().reset_index(name="datasets")
    c1.plotly_chart(
        px.bar(doc, x="fonte", y="datasets", color="nivel_documentacao",
               color_discrete_sequence=PALETA, title="Documentacao por fonte"),
        use_container_width=True,
    )

    # Presença de metadados
    meta = df["metadados"].value_counts().reset_index()
    meta.columns = ["metadados", "datasets"]
    c2.plotly_chart(
        px.pie(meta, names="metadados", values="datasets",
               color_discrete_sequence=PALETA, title="Presenca de metadados"),
        use_container_width=True,
    )

    # Sunburst: fonte → área → nível de documentação
    st.subheader("Sunburst: Hierarquia fonte → area → documentacao")
    df_sun = df[~df["nivel_documentacao"].isin(["nao se aplica"])].copy()
    df_sun["count"] = 1
    fig_sun = px.sunburst(
        df_sun,
        path=["fonte", "area", "nivel_documentacao"],
        values="count",
        color="nivel_documentacao",
        color_discrete_map={
            "bom": CORES["verde"],
            "parcial": CORES["laranja"],
            "ausente": CORES["vermelho"],
        },
        title="Hierarquia: fonte → area → nivel de documentacao",
    )
    st.plotly_chart(fig_sun, use_container_width=True)

    # Documentação por área
    doc_area = df.groupby(["area", "nivel_documentacao"]).size().reset_index(name="datasets")
    st.plotly_chart(
        px.bar(doc_area, x="area", y="datasets", color="nivel_documentacao",
               color_discrete_sequence=PALETA, barmode="group",
               title="Nivel de documentacao por area"),
        use_container_width=True,
    )

    st.subheader("Datasets com documentacao ausente")
    st.dataframe(df[df["nivel_documentacao"].eq("ausente")], use_container_width=True)


# ---------------------------------------------------------------------------
# Seção: Tabela Completa
# ---------------------------------------------------------------------------

def tabela_completa(df: pd.DataFrame) -> None:
    c1, c2, c3 = st.columns(3)
    fontes = c1.multiselect("Fonte", sorted(df["fonte"].unique()), default=sorted(df["fonte"].unique()))
    areas = c2.multiselect("Area", sorted(df["area"].unique()), default=sorted(df["area"].unique()))
    problema = c3.selectbox("Tipo de problema", ["todos", "qualquer problema", *PROBLEMAS])

    filtrado = df[df["fonte"].isin(fontes) & df["area"].isin(areas)]
    if problema == "qualquer problema":
        filtrado = filtrado[dataset_com_problema(filtrado)]
    elif problema in PROBLEMAS:
        filtrado = filtrado[filtrado[problema].eq("sim")]

    filtrado_exibir = filtrado.copy()
    filtrado_exibir["score"] = calcular_score(filtrado_exibir)

    st.dataframe(filtrado_exibir, use_container_width=True)
    st.download_button(
        "Baixar CSV filtrado",
        filtrado_exibir.to_csv(index=False).encode("utf-8"),
        "matriz_auditoria_filtrada.csv",
        "text/csv",
    )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

st.set_page_config(page_title="Auditoria de Datasets de IA", layout="wide")
st.sidebar.title("Auditoria IA")
pagina = st.sidebar.radio(
    "Secao",
    ["Visao Geral", "Problemas de Qualidade", "Score e Ranking", "Documentacao e Metadados", "Tabela Completa"],
)

st.title("Painel de Auditoria de Datasets Publicos para IA")
dados = carregar_dados()

if pagina == "Visao Geral":
    visao_geral(dados)
elif pagina == "Problemas de Qualidade":
    problemas_qualidade(dados)
elif pagina == "Score e Ranking":
    score_ranking(dados)
elif pagina == "Documentacao e Metadados":
    documentacao_metadados(dados)
else:
    tabela_completa(dados)
