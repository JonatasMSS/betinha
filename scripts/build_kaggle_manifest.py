from pathlib import Path

import pandas as pd
from kaggle.api.kaggle_api_extended import KaggleApi


TEXT_EXTS = {".csv", ".tsv", ".txt", ".json", ".jsonl", ".xlsx"}
MEDIA_EXTS = {".mp3", ".wav", ".flac", ".ogg", ".mp4", ".avi", ".mov", ".mkv", ".jpg", ".jpeg", ".png", ".gif", ".webp"}
MAX_DOWNLOAD_BYTES = 500 * 1024 * 1024


def extensao(nome: str) -> str:
    return Path(nome).suffix.lower()


def elegivel(arquivos: list[str]) -> bool:
    exts = {extensao(nome) for nome in arquivos}
    return bool(exts & TEXT_EXTS) and not bool(exts & MEDIA_EXTS)


def main() -> None:
    api = KaggleApi()
    api.authenticate()

    escolhidos = []
    page = 1
    while len(escolhidos) < 30 and page <= 20:
        for ds in api.dataset_list(sort_by="votes", page=page, max_size=MAX_DOWNLOAD_BYTES):
            ref = getattr(ds, "ref", None)
            if not ref:
                continue
            try:
                arquivos = [item.name for item in api.dataset_list_files(ref).files]
            except Exception:
                continue
            if not elegivel(arquivos):
                continue
            escolhidos.append(
                {
                    "ref": ref,
                    "titulo": getattr(ds, "title", ref),
                    "url": f"https://www.kaggle.com/datasets/{ref}",
                    "votos": getattr(ds, "voteCount", ""),
                    "tamanho_bytes": getattr(ds, "totalBytes", ""),
                    "arquivos": ";".join(arquivos),
                }
            )
            if len(escolhidos) == 30:
                break
        page += 1

    if len(escolhidos) < 30:
        raise SystemExit(f"Apenas {len(escolhidos)} datasets elegiveis encontrados.")

    Path("data").mkdir(exist_ok=True)
    pd.DataFrame(escolhidos).to_csv("data/kaggle_manifest.csv", index=False)
    print("Manifesto salvo em data/kaggle_manifest.csv")


if __name__ == "__main__":
    main()


