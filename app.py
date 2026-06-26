from pathlib import Path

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

CORES = {
    "azul": "#2563eb",
    "verde": "#16a34a",
    "laranja": "#f97316",
    "vermelho": "#dc2626",
    "roxo": "#7c3aed",
    "cinza": "#64748b",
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
    for col in df.select_dtypes(include="object").columns:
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


def kpi(label: str, valor: str) -> None:
    st.metric(label, valor)


def visao_geral(df: pd.DataFrame) -> None:
    total = len(df)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total de datasets", total)
    c2.metric("% com problema de qualidade", f"{dataset_com_problema(df).mean() * 100:.1f}%")
    c3.metric("% com documentacao ausente/parcial", f"{df['nivel_documentacao'].isin(['ausente', 'parcial']).mean() * 100:.1f}%")
    c4.metric("% com metadados ausentes", f"{df['metadados'].eq('nao').mean() * 100:.1f}%")

    c1, c2 = st.columns(2)
    fonte = df["fonte"].value_counts().reset_index()
    fonte.columns = ["fonte", "datasets"]
    c1.plotly_chart(px.bar(fonte, x="fonte", y="datasets", color="fonte", color_discrete_sequence=PALETA, title="Distribuicao por fonte"), use_container_width=True)

    area = df["area"].value_counts().reset_index()
    area.columns = ["area", "datasets"]
    c2.plotly_chart(px.pie(area, names="area", values="datasets", color_discrete_sequence=PALETA, title="Distribuicao por area"), use_container_width=True)


def problemas_qualidade(df: pd.DataFrame) -> None:
    freq = pd.DataFrame(
        {
            "problema": [
                "Valores ausentes",
                "Duplicatas",
                "Outliers",
                "Inconsistencia de formato",
                "Desbalanceamento de classes",
            ],
            "datasets": [
                tem_problema(df["valores_ausentes"]).sum(),
                tem_problema(df["duplicatas"]).sum(),
                tem_problema(df["outliers"]).sum(),
                tem_problema(df["inconsistencia_formato"]).sum(),
                df["desbalanceamento_classes"].eq("sim").sum(),
            ],
        }
    ).sort_values("datasets")
    st.plotly_chart(px.bar(freq, x="datasets", y="problema", orientation="h", color="problema", color_discrete_sequence=PALETA, title="Frequencia de problemas"), use_container_width=True)

    c1, c2 = st.columns(2)
    c1.plotly_chart(px.scatter(df, x="linhas", y="perc_ausentes", color="area", hover_name="nome", color_discrete_sequence=PALETA, title="Linhas vs % de valores ausentes"), use_container_width=True)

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
    c2.plotly_chart(go.Figure(data=go.Heatmap(z=cooc.values, x=cooc.columns, y=cooc.index, colorscale="Blues")).update_layout(title="Co-ocorrencia de problemas"), use_container_width=True)


def documentacao_metadados(df: pd.DataFrame) -> None:
    c1, c2 = st.columns(2)
    doc = df.groupby(["fonte", "nivel_documentacao"]).size().reset_index(name="datasets")
    c1.plotly_chart(px.bar(doc, x="fonte", y="datasets", color="nivel_documentacao", color_discrete_sequence=PALETA, title="Documentacao por fonte"), use_container_width=True)

    meta = df["metadados"].value_counts().reset_index()
    meta.columns = ["metadados", "datasets"]
    c2.plotly_chart(px.pie(meta, names="metadados", values="datasets", color_discrete_sequence=PALETA, title="Presenca de metadados"), use_container_width=True)

    st.subheader("Datasets com documentacao ausente")
    st.dataframe(df[df["nivel_documentacao"].eq("ausente")], use_container_width=True)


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

    st.dataframe(filtrado, use_container_width=True)
    st.download_button(
        "Baixar CSV filtrado",
        filtrado.to_csv(index=False).encode("utf-8"),
        "matriz_auditoria_filtrada.csv",
        "text/csv",
    )


st.set_page_config(page_title="Auditoria de Datasets de IA", layout="wide")
st.sidebar.title("Auditoria IA")
pagina = st.sidebar.radio("Secao", ["Visao Geral", "Problemas de Qualidade", "Documentacao e Metadados", "Tabela Completa"])

st.title("Painel de Auditoria de Datasets Publicos para IA")
dados = carregar_dados()

if pagina == "Visao Geral":
    visao_geral(dados)
elif pagina == "Problemas de Qualidade":
    problemas_qualidade(dados)
elif pagina == "Documentacao e Metadados":
    documentacao_metadados(dados)
else:
    tabela_completa(dados)
