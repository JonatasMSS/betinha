from pathlib import Path
from zipfile import ZipFile

import pandas as pd
from kaggle.api.kaggle_api_extended import KaggleApi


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


def arquivo_para_baixar(arquivos: str) -> str | None:
    for nome in str(arquivos).split(";"):
        if Path(nome).suffix.lower() in EXTS_TABULARES:
            return nome
    return None


def baixar_amostra(ref: str, pasta: Path, api: KaggleApi, arquivos: str) -> None:
    nome = arquivo_para_baixar(arquivos)
    if not nome:
        return
    try:
        api.dataset_download_file(ref, nome, path=str(pasta), quiet=True)
    except Exception:
        return
    for zip_path in pasta.glob("*.zip"):
        with ZipFile(zip_path) as zip_file:
            zip_file.extractall(pasta)


def tipo_predominante(df: pd.DataFrame) -> str:
    textos = sum(df[col].dtype == "object" for col in df.columns)
    numericos = len(df.select_dtypes(include="number").columns)
    if textos and numericos:
        return "misto"
    if textos:
        return "texto"
    return "numerico"


def auditar(ref: str, titulo: str, api: KaggleApi, arquivos: str = "") -> dict:
    pasta = Path("data/raw") / ref.replace("/", "__")
    pasta.mkdir(parents=True, exist_ok=True)
    if not any(pasta.iterdir()):
        baixar_amostra(ref, pasta, api, arquivos)

    arquivo = primeiro_csv(pasta)
    if not arquivo:
        return dict.fromkeys(COLUNAS, "nao se aplica") | {"nome": titulo, "fonte": "Kaggle"}

    try:
        df = ler_amostra(arquivo)
    except Exception:
        return dict.fromkeys(COLUNAS, "nao se aplica") | {"nome": titulo, "fonte": "Kaggle"}

    celulas = max(df.shape[0] * df.shape[1], 1)
    ausentes = int(df.isna().sum().sum())
    duplicatas = int(df.duplicated().sum())

    return {
        "nome": titulo,
        "fonte": "Kaggle",
        "area": "nao classificada",
        "linhas": len(df),
        "colunas": len(df.columns),
        "tipos_dados": tipo_predominante(df),
        "valores_ausentes": "sim" if ausentes else "nao",
        "perc_ausentes": round(ausentes / celulas * 100, 2),
        "duplicatas": "sim" if duplicatas else "nao",
        "outliers": "nao",
        "inconsistencia_formato": "nao",
        "desbalanceamento_classes": "nao se aplica",
        "nivel_documentacao": "parcial",
        "metadados": "sim",
    }


def main() -> None:
    manifesto = Path("data/kaggle_manifest.csv")
    if not manifesto.exists():
        raise SystemExit("Execute primeiro: python scripts/build_kaggle_manifest.py")

    api = KaggleApi()
    api.authenticate()
    manifest = pd.read_csv(manifesto)
    linhas = [
        auditar(row["ref"], row["titulo"], api, row.get("arquivos", ""))
        for _, row in manifest.head(30).iterrows()
    ]
    pd.DataFrame(linhas, columns=COLUNAS).to_csv("data/audit_matrix.csv", index=False)
    print("Matriz salva em data/audit_matrix.csv")


if __name__ == "__main__":
    main()
