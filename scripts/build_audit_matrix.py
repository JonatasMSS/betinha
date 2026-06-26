"""Gera a matriz de auditoria a partir dos datasets brutos já baixados.

Melhorias sobre a versão anterior:
- Classificação automática de área por palavras-chave no título
- Detecção de outliers via IQR (>5% dos valores fora dos limites)
- Detecção de inconsistência de formato (datas mistas, mixed case, etc.)
- Detecção de desbalanceamento de classes (classe > 80%)
- Heurística melhorada para tipos de dados (texto, misto, numérico)
- Avaliação de nível de documentação (presença de README, etc.)
- Avaliação de metadados (nomes genéricos de colunas)
"""

import re
from pathlib import Path
from zipfile import ZipFile

import pandas as pd

try:
    from kaggle.api.kaggle_api_extended import KaggleApi
except ImportError:
    KaggleApi = None  # type: ignore[assignment,misc]


MAX_DOWNLOAD_BYTES = 500 * 1024 * 1024
AMOSTRA_ROWS = 5000
EXTS_TABULARES = {".csv", ".tsv", ".xlsx"}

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

# ---------------------------------------------------------------------------
# Classificação de área
# ---------------------------------------------------------------------------
AREA_KEYWORDS: dict[str, list[str]] = {
    "saude": [
        "heart", "diabetes", "cancer", "stroke", "medical", "health",
        "covid", "corona", "virus", "suicide", "pima", "breast",
        "disease", "hospital", "clinical", "patient",
    ],
    "financas": [
        "fraud", "credit", "bitcoin", "stock", "loan", "finance",
        "insurance", "bank", "price", "cost",
    ],
    "entretenimento": [
        "netflix", "movie", "tmdb", "wine review", "hotel", "game",
        "pokemon", "animal crossing", "comic", "character", "booking",
        "play store", "youtube",
    ],
    "educacao": [
        "student", "exam", "iris", "fashion mnist", "university",
        "school", "education",
    ],
    "negocios": [
        "e-commerce", "olist", "customer", "personality", "hr ",
        "employee", "attrition", "churn", "telco", "avocado",
        "sales", "marketing",
    ],
    "social": [
        "happiness", "world", "demographic", "population",
        "country", "survey",
    ],
}


def classificar_area(titulo: str) -> str:
    """Classifica a área do dataset com base em palavras-chave no título."""
    titulo_lower = titulo.lower()
    for area, keywords in AREA_KEYWORDS.items():
        for kw in keywords:
            if kw in titulo_lower:
                return area
    return "outros"


# ---------------------------------------------------------------------------
# Leitura de amostras
# ---------------------------------------------------------------------------

def primeiro_csv(pasta: Path) -> Path | None:
    for padrao in ("*.csv", "*.tsv", "*.xlsx"):
        arquivo = next(pasta.rglob(padrao), None)
        if arquivo:
            return arquivo
    return None


def ler_amostra(arquivo: Path) -> pd.DataFrame:
    if arquivo.suffix.lower() == ".xlsx":
        return pd.read_excel(arquivo, nrows=AMOSTRA_ROWS)
    sep = "\t" if arquivo.suffix.lower() == ".tsv" else ","
    return pd.read_csv(arquivo, sep=sep, nrows=AMOSTRA_ROWS, low_memory=False)


# ---------------------------------------------------------------------------
# Detecção de outliers (IQR)
# ---------------------------------------------------------------------------

def detectar_outliers(df: pd.DataFrame, limiar: float = 0.05) -> bool:
    """Retorna True se qualquer coluna numérica tem >limiar de outliers via IQR."""
    numericas = df.select_dtypes(include="number")
    if numericas.empty:
        return False

    for col in numericas.columns:
        serie = numericas[col].dropna()
        if len(serie) < 10:
            continue
        q1 = serie.quantile(0.25)
        q3 = serie.quantile(0.75)
        iqr = q3 - q1
        if iqr == 0:
            continue
        inferior = q1 - 1.5 * iqr
        superior = q3 + 1.5 * iqr
        outliers = ((serie < inferior) | (serie > superior)).sum()
        if outliers / len(serie) > limiar:
            return True
    return False


# ---------------------------------------------------------------------------
# Detecção de inconsistência de formato
# ---------------------------------------------------------------------------

_DATE_PATTERNS = [
    re.compile(r"\d{4}-\d{2}-\d{2}"),       # YYYY-MM-DD
    re.compile(r"\d{2}/\d{2}/\d{4}"),        # DD/MM/YYYY ou MM/DD/YYYY
    re.compile(r"\d{2}-\d{2}-\d{4}"),        # DD-MM-YYYY
    re.compile(r"\d{4}/\d{2}/\d{2}"),        # YYYY/MM/DD
]

_DTYPES_TEXTO = ["object", "string"]


def _tem_datas_mistas(serie: pd.Series) -> bool:
    """Verifica se uma série de texto contém múltiplos formatos de data."""
    amostra = serie.dropna().head(200).astype(str)
    formatos_encontrados = set()
    for padrao in _DATE_PATTERNS:
        if amostra.str.contains(padrao, na=False).any():
            formatos_encontrados.add(padrao.pattern)
    return len(formatos_encontrados) > 1


def _tem_mixed_case(serie: pd.Series) -> bool:
    """Verifica se uma coluna de texto tem mixed case para os mesmos valores."""
    amostra = serie.dropna().astype(str)
    if len(amostra) < 5:
        return False
    valores_unicos = amostra.unique()
    valores_lower = {v.lower() for v in valores_unicos}
    # Se há menos valores únicos no lower, significa que há mixed case
    if len(valores_lower) < len(valores_unicos) and len(valores_unicos) <= 100:
        return True
    return False


def _tem_separadores_inconsistentes(serie: pd.Series) -> bool:
    """Verifica se há números formatados com separadores inconsistentes."""
    amostra = serie.dropna().head(300).astype(str)
    # Contar ocorrências de formatos numéricos diferentes
    com_virgula = amostra.str.match(r"^\d{1,3}(,\d{3})+(\.\d+)?$", na=False).sum()
    com_ponto = amostra.str.match(r"^\d{1,3}(\.\d{3})+(,\d+)?$", na=False).sum()
    return com_virgula > 0 and com_ponto > 0


def detectar_inconsistencia_formato(df: pd.DataFrame) -> bool:
    """Retorna True se detectar inconsistências de formato nas colunas."""
    colunas_texto = df.select_dtypes(include=_DTYPES_TEXTO).columns
    for col in colunas_texto:
        serie = df[col]
        if _tem_datas_mistas(serie):
            return True
        if _tem_mixed_case(serie):
            return True
        if _tem_separadores_inconsistentes(serie):
            return True

    # Verificar colunas texto que deveriam ser numéricas (mix de números e strings)
    for col in colunas_texto:
        amostra = df[col].dropna().head(300)
        num_convertidas = pd.to_numeric(amostra, errors="coerce").notna().sum()
        total = len(amostra)
        if total > 0 and 0.15 < num_convertidas / total < 0.85:
            return True

    # Verificar se alguma coluna numérica tem valores extremamente esparsos
    # (indicando possível mix de unidades)
    for col in df.select_dtypes(include="number").columns:
        serie = df[col].dropna()
        if len(serie) < 10:
            continue
        # Se o range é enorme comparado ao desvio padrão
        std = serie.std()
        if std > 0:
            rng = serie.max() - serie.min()
            if rng / std > 50 and serie.nunique() > 20:
                # Possível mix de unidades ou formatos
                return True

    return False


# ---------------------------------------------------------------------------
# Detecção de desbalanceamento de classes
# ---------------------------------------------------------------------------

def detectar_desbalanceamento(df: pd.DataFrame, limiar: float = 0.80) -> bool:
    """Retorna True se alguma coluna categórica com ≤10 categorias
    tem uma classe com >limiar das observações."""
    for col in df.columns:
        serie = df[col].dropna()
        if len(serie) < 10:
            continue
        n_unicos = serie.nunique()
        if 2 <= n_unicos <= 10:
            freq = serie.value_counts(normalize=True)
            if freq.iloc[0] > limiar:
                return True
    return False


# ---------------------------------------------------------------------------
# Tipo de dados predominante
# ---------------------------------------------------------------------------

def tipo_predominante(df: pd.DataFrame) -> str:
    """Classifica o tipo predominante: numerico, texto ou misto."""
    colunas_texto = df.select_dtypes(include=_DTYPES_TEXTO).columns
    colunas_num = df.select_dtypes(include="number").columns

    n_texto = len(colunas_texto)
    n_num = len(colunas_num)
    total = n_texto + n_num

    if total == 0:
        return "numerico"

    # Verificar se tem colunas de texto longo (média > 50 chars)
    tem_texto_longo = False
    for col in colunas_texto:
        media_chars = df[col].dropna().astype(str).str.len().mean()
        if media_chars > 50:
            tem_texto_longo = True
            break

    if n_texto > 0 and n_num > 0:
        return "misto"
    if n_texto > 0 or tem_texto_longo:
        return "texto"
    return "numerico"


# ---------------------------------------------------------------------------
# Avaliação de documentação e metadados
# ---------------------------------------------------------------------------

_NOMES_GENERICOS = re.compile(
    r"^(v\d+|col_?\d+|unnamed|feature_?\d+|x\d+|var_?\d+|column_?\d+|pixel\d+|f\d+)$",
    re.IGNORECASE,
)


def avaliar_documentacao(arquivos_str: str, pasta: Path) -> str:
    """Avalia o nível de documentação baseado nos arquivos do manifesto.

    Usa a lista de arquivos do manifesto do Kaggle para avaliar
    a documentação sem depender de downloads completos.
    """
    nomes = [n.strip().lower() for n in str(arquivos_str).split(";") if n.strip()]

    tem_readme = any("readme" in n for n in nomes)
    tabulares = [n for n in nomes if n.endswith((".csv", ".tsv", ".xlsx"))]
    tem_json = any(n.endswith(".json") for n in nomes)
    tem_sqlite = any(n.endswith((".sqlite", ".db")) for n in nomes)
    tem_multiplos_tabulares = len(tabulares) > 2
    tem_dois_tabulares = len(tabulares) >= 2

    # Verificar também o que temos localmente
    locais = list(pasta.rglob("*"))
    nomes_locais = {a.name.lower() for a in locais if a.is_file()}
    tem_readme_local = any("readme" in n for n in nomes_locais)

    if tem_readme or tem_readme_local:
        return "bom"
    if tem_multiplos_tabulares and (tem_json or tem_sqlite):
        return "bom"
    if tem_dois_tabulares or tem_json:
        return "parcial"
    # Arquivo único sem documentação auxiliar
    return "ausente"


def avaliar_metadados(df: pd.DataFrame) -> str:
    """Avalia se as colunas têm nomes descritivos ou genéricos."""
    colunas = df.columns.tolist()
    if not colunas:
        return "nao"
    genericas = sum(1 for c in colunas if _NOMES_GENERICOS.match(str(c)))
    # Se mais de 20% das colunas são genéricas, considerar metadados ruins
    if genericas / len(colunas) > 0.2:
        return "nao"
    return "sim"


# ---------------------------------------------------------------------------
# Download (caso precise re-baixar)
# ---------------------------------------------------------------------------

def arquivo_para_baixar(arquivos: str) -> str | None:
    for nome in str(arquivos).split(";"):
        if Path(nome).suffix.lower() in EXTS_TABULARES:
            return nome
    return None


def baixar_amostra(ref: str, pasta: Path, api: object, arquivos: str) -> None:
    nome = arquivo_para_baixar(arquivos)
    if not nome:
        return
    try:
        api.dataset_download_file(ref, nome, path=str(pasta), quiet=True)  # type: ignore[union-attr]
    except Exception:
        return
    for zip_path in pasta.glob("*.zip"):
        with ZipFile(zip_path) as zip_file:
            zip_file.extractall(pasta)


# ---------------------------------------------------------------------------
# Função principal de auditoria
# ---------------------------------------------------------------------------

def auditar(ref: str, titulo: str, api: object | None = None, arquivos: str = "") -> dict:
    """Audita um dataset e retorna um dicionário com as colunas da matriz."""
    pasta = Path("data/raw") / ref.replace("/", "__")
    pasta.mkdir(parents=True, exist_ok=True)

    if not any(pasta.iterdir()) and api is not None:
        baixar_amostra(ref, pasta, api, arquivos)

    arquivo = primeiro_csv(pasta)
    if not arquivo:
        return dict.fromkeys(COLUNAS, "nao se aplica") | {
            "nome": titulo,
            "fonte": "Kaggle",
            "area": classificar_area(titulo),
        }

    try:
        df = ler_amostra(arquivo)
    except Exception:
        return dict.fromkeys(COLUNAS, "nao se aplica") | {
            "nome": titulo,
            "fonte": "Kaggle",
            "area": classificar_area(titulo),
        }

    celulas = max(df.shape[0] * df.shape[1], 1)
    ausentes = int(df.isna().sum().sum())
    duplicatas = int(df.duplicated().sum())

    return {
        "nome": titulo,
        "fonte": "Kaggle",
        "area": classificar_area(titulo),
        "linhas": len(df),
        "colunas": len(df.columns),
        "tipos_dados": tipo_predominante(df),
        "valores_ausentes": "sim" if ausentes else "nao",
        "perc_ausentes": round(ausentes / celulas * 100, 2),
        "duplicatas": "sim" if duplicatas else "nao",
        "outliers": "sim" if detectar_outliers(df) else "nao",
        "inconsistencia_formato": "sim" if detectar_inconsistencia_formato(df) else "nao",
        "desbalanceamento_classes": "sim" if detectar_desbalanceamento(df) else "nao",
        "nivel_documentacao": avaliar_documentacao(arquivos, pasta),
        "metadados": avaliar_metadados(df),
    }


def main() -> None:
    manifesto = Path("data/kaggle_manifest.csv")
    if not manifesto.exists():
        raise SystemExit("Execute primeiro: python scripts/build_kaggle_manifest.py")

    api = None
    if KaggleApi is not None:
        try:
            api = KaggleApi()
            api.authenticate()
        except Exception:
            api = None
            print("Kaggle API não disponível. Usando apenas dados locais.")

    manifest = pd.read_csv(manifesto)
    linhas = []
    for _, row in manifest.head(30).iterrows():
        titulo = row["titulo"]
        ref = row["ref"]
        print(f"Auditando: {titulo}...")
        resultado = auditar(ref, titulo, api, row.get("arquivos", ""))
        linhas.append(resultado)

    pd.DataFrame(linhas, columns=COLUNAS).to_csv("data/audit_matrix.csv", index=False)
    print(f"\nMatriz salva em data/audit_matrix.csv ({len(linhas)} datasets)")


if __name__ == "__main__":
    main()
