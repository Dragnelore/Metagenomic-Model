#!/usr/bin/env python3
import argparse
import os
import time
import requests

ENA_SEARCH = "https://www.ebi.ac.uk/ena/portal/api/search"
ENA_FILEREPORT = "https://www.ebi.ac.uk/ena/portal/api/filereport"


def build_fielded_query(free_text: str) -> str:
    words = [w.strip() for w in free_text.split() if w.strip()]
    if not words:
        return ""
    text_fields = ["description", "sample_title", "study_title", "sample_description"]
    def clause(word: str) -> str:
        w = word.replace('"', '\\"')
        ors = " OR ".join([f'{f}="{w}"' for f in text_fields])
        return f"({ors})"
    return " AND ".join([clause(w) for w in words])


def search_run_candidates(free_text_query: str, limit: int) -> list[str]:
    """
    Ищет кандидатов run_accession в ENA по текстовому запросу,
    отбирая только небольшие метагеномы (по read_count).
    """

    ena_query = build_fielded_query(free_text_query)
    if not ena_query:
        return []

    params = {
        "result": "read_run",
        "query": ena_query,
        "fields": "run_accession,read_count",
        "format": "tsv",
        "limit": limit * 5,              # берём с запасом, потом отфильтруем
        "includeMetagenomes": "true",
    }

    r = requests.get(ENA_SEARCH, params=params, timeout=30)
    r.raise_for_status()

    lines = r.text.strip().splitlines()
    if len(lines) <= 1:
        return []

    runs = []
    for line in lines[1:]:
        parts = line.split("\t")

        run = parts[0].strip()
        if not run:
            continue

        # read_count может быть пустым → пропускаем
        try:
            read_count = int(parts[1])
        except (IndexError, ValueError):
            continue

        # 🔽 ВОТ ЗДЕСЬ ОГРАНИЧЕНИЕ РАЗМЕРА
        if read_count <= 2_000_000:
            runs.append(run)

        if len(runs) >= limit:
            break

    return runs


def links_for_run(run: str) -> list[str]:
    # Для SRR/ERR часто работает именно submitted_ftp, поэтому берём оба поля.
    params = {
        "accession": run,
        "result": "read_run",
        "fields": "run_accession,fastq_ftp,submitted_ftp",
        "format": "tsv",
    }
    r = requests.get(ENA_FILEREPORT, params=params, timeout=30)
    r.raise_for_status()

    lines = r.text.strip().splitlines()
    if len(lines) <= 1:
        return []

    parts = lines[1].split("\t")
    fastq_ftp = parts[1].strip() if len(parts) > 1 else ""
    submitted_ftp = parts[2].strip() if len(parts) > 2 else ""
    blob = fastq_ftp or submitted_ftp
    if not blob:
        return []

    out = []
    for item in blob.split(";"):
        item = item.strip()
        if not item:
            continue
        # бывает "ftp://..." — тогда оставляем как есть и просто заменяем на https://
        if item.startswith("ftp://"):
            item = "https://" + item[len("ftp://"):]
        elif not item.startswith("http"):
            item = "https://" + item
        out.append(item)

    # unique keep order
    seen = set()
    uniq = []
    for u in out:
        if u not in seen:
            seen.add(u)
            uniq.append(u)
    return uniq


def download(url: str, outdir: str):
    os.makedirs(outdir, exist_ok=True)
    fname = os.path.join(outdir, os.path.basename(url))
    if os.path.exists(fname):
        print(f"[skip] {fname}")
        return

    print(f"[dl] {fname}")
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with open(fname, "wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query", help='например: "forest soil metagenome"')
    ap.add_argument("n", type=int, help="сколько образцов (run) скачать")
    ap.add_argument("-o", "--out", default="data", help="папка для файлов")
    ap.add_argument("--pool", type=int, default=400, help="сколько кандидатов просмотреть (default: 400)")
    ap.add_argument("--sleep", type=float, default=0.2, help="пауза между запросами к ENA (default: 0.2)")
    args = ap.parse_args()

    candidates = search_run_candidates(args.query, args.pool)
    if not candidates:
        print("No run accessions found for this query.")
        return

    chosen_runs = []
    all_links = []

    print("Finding runs with FASTQ links...")
    for run in candidates:
        if len(chosen_runs) >= args.n:
            break
        try:
            links = links_for_run(run)
        except Exception as e:
            # пропускаем проблемные run’ы/временные сбои
            continue

        if links:
            chosen_runs.append(run)
            all_links.extend(links)
            print(f"  [ok] {run} -> {len(links)} file(s)")

        time.sleep(args.sleep)

    print("\nRuns selected:")
    for r in chosen_runs:
        print(" ", r)

    print(f"\nFASTQ links found: {len(all_links)}")
    if not all_links:
        print("No FASTQ links were found. Try a broader query (e.g. remove 'soil' or add 'shotgun').")
        return

    for url in all_links:
        download(url, args.out)
        time.sleep(args.sleep)

    print("\nDone.")


if __name__ == "__main__":
    main()
