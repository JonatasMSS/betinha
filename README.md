# 🔍 Auditoria de Datasets Públicos para IA

Painel interativo em Streamlit para auditoria automatizada de qualidade de datasets públicos usados em projetos de Inteligência Artificial.

O projeto coleta datasets populares do Kaggle, analisa automaticamente problemas de qualidade (valores ausentes, duplicatas, outliers, inconsistências de formato, desbalanceamento de classes) e apresenta os resultados em um dashboard com gráficos interativos.

---

## 📸 Screenshots

### Visão Geral
KPIs de qualidade, distribuição por fonte/área e treemap interativo.

### Problemas de Qualidade
Frequência de problemas, co-ocorrência entre defeitos e radar chart comparativo por área.

### Score e Ranking
Sistema de pontuação (0-10) com ranking dos melhores e piores datasets.

### Documentação e Metadados
Sunburst hierárquico (fonte → área → documentação) e análise de metadados.

---

## 🚀 Como Executar

### Pré-requisitos

- Python 3.11+
- Conta no Kaggle com API Key configurada (apenas para coletar novos datasets)

### Instalação

```bash
# Clonar o repositório
git clone <url-do-repositorio>
cd Projeto-Betinha

# Criar ambiente virtual
python -m venv .venv

# Ativar ambiente virtual
# Windows:
.venv\Scripts\activate
# Linux/Mac:
source .venv/bin/activate

# Instalar dependências
pip install -r requirements.txt
```

### Executar o Dashboard

```bash
streamlit run app.py
```

O painel será aberto em `http://localhost:8501`.

---

## 📁 Estrutura do Projeto

```
Projeto Betinha/
├── app.py                          # Dashboard Streamlit principal
├── requirements.txt                # Dependências Python
├── data/
│   ├── audit_matrix.csv            # Matriz de auditoria gerada
│   ├── kaggle_manifest.csv         # Lista dos 30 datasets selecionados
│   └── raw/                        # Amostras brutas dos datasets (CSV)
└── scripts/
    ├── build_kaggle_manifest.py    # Seleciona os top 30 datasets do Kaggle
    └── build_audit_matrix.py       # Audita cada dataset e gera a matriz
```

---

## 🔧 Pipeline de Dados

O projeto segue um pipeline de 3 etapas:

### 1. Seleção de Datasets (`build_kaggle_manifest.py`)

Busca os 30 datasets mais votados do Kaggle que contenham arquivos tabulares (CSV, TSV, XLSX), excluindo datasets de mídia.

```bash
python scripts/build_kaggle_manifest.py
```

> Requer a [API do Kaggle](https://www.kaggle.com/docs/api) configurada (`~/.kaggle/kaggle.json`).

### 2. Auditoria Automatizada (`build_audit_matrix.py`)

Para cada dataset, executa as seguintes verificações:

| Verificação | Método |
|---|---|
| **Área temática** | Classificação por palavras-chave no título |
| **Valores ausentes** | Contagem de `NaN` no DataFrame |
| **Duplicatas** | `DataFrame.duplicated()` |
| **Outliers** | IQR — marca "sim" se >5% dos valores de alguma coluna estão fora de [Q1 - 1.5×IQR, Q3 + 1.5×IQR] |
| **Inconsistência de formato** | Detecção de datas mistas, mixed case e separadores numéricos inconsistentes |
| **Desbalanceamento de classes** | Colunas categóricas com ≤10 categorias onde uma classe tem >80% |
| **Tipo de dados** | Heurística baseada em proporção de colunas texto vs numéricas |
| **Documentação** | Presença de README e arquivos auxiliares no manifesto |
| **Metadados** | Avaliação de nomes genéricos de colunas (V1, pixel0, etc.) |

```bash
python scripts/build_audit_matrix.py
```

### 3. Visualização (`app.py`)

Dashboard Streamlit com 5 seções:

- **Visão Geral** — KPIs, distribuições por fonte/área, treemap
- **Problemas de Qualidade** — Frequência, co-ocorrência, radar chart por área, scatter plot
- **Score e Ranking** — Score de qualidade (0-10), histograma, top/bottom 5
- **Documentação e Metadados** — Sunburst hierárquico, análise por fonte e área
- **Tabela Completa** — Filtros interativos, visualização e download CSV

---

## 📊 Score de Qualidade

Cada dataset recebe uma nota de 0 a 10:

| Critério | Penalidade |
|---|---|
| Valores ausentes | -2.0 |
| Duplicatas | -2.0 |
| Outliers | -2.0 |
| Inconsistência de formato | -1.5 |
| Desbalanceamento de classes | -1.0 |
| Documentação ausente | -1.0 |
| Documentação parcial | -0.5 |
| Metadados ausentes | -0.5 |

---

## 🛠️ Tecnologias

- **[Streamlit](https://streamlit.io/)** — Framework para o dashboard
- **[Plotly](https://plotly.com/python/)** — Gráficos interativos
- **[Pandas](https://pandas.pydata.org/)** — Manipulação de dados
- **[Kaggle API](https://github.com/Kaggle/kaggle-api)** — Coleta de datasets

---

## 📋 Colunas da Matriz de Auditoria

| Coluna | Tipo | Descrição |
|---|---|---|
| `nome` | texto | Nome do dataset |
| `fonte` | texto | Origem (ex: Kaggle) |
| `area` | texto | Área temática (saúde, finanças, entretenimento, etc.) |
| `linhas` | inteiro | Número de linhas na amostra |
| `colunas` | inteiro | Número de colunas |
| `tipos_dados` | texto | Tipo predominante (numérico, texto, misto) |
| `valores_ausentes` | sim/não | Presença de valores faltantes |
| `perc_ausentes` | float | Percentual de células ausentes |
| `duplicatas` | sim/não | Presença de linhas duplicadas |
| `outliers` | sim/não | Presença de outliers (IQR) |
| `inconsistencia_formato` | sim/não | Formatos inconsistentes detectados |
| `desbalanceamento_classes` | sim/não | Classes desbalanceadas |
| `nivel_documentacao` | texto | Nível: bom, parcial ou ausente |
| `metadados` | sim/não | Nomes descritivos nas colunas |

---

## 📄 Licença

Este projeto é de uso acadêmico.
