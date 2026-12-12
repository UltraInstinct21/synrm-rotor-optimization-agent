"""Local Motor-CAD parameter retrieval. Run python -m src.parameter_search --help."""

import argparse
from contextlib import closing
from functools import lru_cache
from itertools import batched
import json
from pathlib import Path
import sqlite3

import yaml

WIKI = Path(__file__).resolve().parents[1] / "workspace/wiki"
MODEL = "BAAI/bge-small-en-v1.5"
FIELDS = ("parameter_name", "category", "units", "input_output", "data_type",
          "default_value", "source_file", "confidence")


@lru_cache(maxsize=1)
def encoder():
    from fastembed import TextEmbedding

    return TextEmbedding(model_name=MODEL, threads=4,
                         cache_dir=str(WIKI.parent / "research_cache" / "models"))


def record(path, wiki):
    _, header, body = path.read_text(encoding="utf-8-sig").split("---\n", 2)
    meta = yaml.load(header, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))
    description = body.split("## Description\n", 1)[1].split("\n## ", 1)[0].strip()
    item = {key: meta.get(key) for key in FIELDS}
    item.update(description=description, page=path.relative_to(wiki).as_posix())
    name = meta["parameter_name"]
    label = next((alias for alias in meta.get("aliases", []) if " " in alias), name)
    passage = f"{label}. {description} {name}. Category: {item['category']}. Units: {item['units']}."
    return item, passage


def exact_sheet_lookup(query: str, wiki: Path = WIKI) -> dict | None:
    """Resolve an exact parameter name straight to its sheet; no index or embedder needed.

    Only surrounding whitespace/quotes/backticks are stripped, so punctuation
    such as ``[RPM]`` is preserved. Case-exact match first, then a
    case-insensitive directory scan. Returns the canonical record dict (same
    shape as ``search``) or None.
    """
    if not isinstance(query, str):
        return None
    name = query.strip().strip("\"'`").strip()
    if not name or len(name) > 200 or any(c in name for c in "/\\\0") or name in (".", ".."):
        return None
    wiki = Path(wiki)
    params = wiki / "motorcad/parameter_database/parameters"
    path = None
    try:
        if (params / f"{name}.md").is_file():
            path = params / f"{name}.md"
        elif params.is_dir():
            wanted = f"{name}.md".lower()
            path = next((p for p in sorted(params.iterdir())
                         if p.name.lower() == wanted and p.is_file()), None)
    except OSError:
        return None
    if path is None:
        return None
    try:
        item, _ = record(path, wiki)
    except (OSError, ValueError, IndexError, KeyError, AttributeError, yaml.YAMLError):
        return None
    # Case-insensitive filesystems (Windows) echo the query's case in the path;
    # report the sheet's true file name instead.
    true_name = item.get("parameter_name")
    if true_name and path.stem != true_name:
        real = params / f"{true_name}.md"
        if real.is_file():
            item["page"] = real.relative_to(wiki).as_posix()
    return item


def database(wiki):
    return wiki.parent / "research_cache" / "motorcad_parameters.sqlite3"


def connect(path):
    import sqlite_vec  # lazy: exact_sheet_lookup must work without the vector extra

    db = sqlite3.connect(path)
    db.enable_load_extension(True)
    try:
        sqlite_vec.load(db)
    finally:
        db.enable_load_extension(False)
    return db


def build(wiki=WIKI):
    paths = sorted((wiki / "motorcad/parameter_database/parameters").glob("*.md"))
    if not paths:
        raise ValueError("No parameter sheets found")
    path = database(wiki)
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("DROP TABLE IF EXISTS parameters")
        db.execute("CREATE TABLE parameters(name TEXT COLLATE NOCASE, item TEXT, vector BLOB)")
        db.execute("CREATE INDEX by_name ON parameters(name)")
        for batch in batched(paths, 128):
            records = [record(p, wiki) for p in batch]
            vectors = encoder().passage_embed([text for _, text in records])
            db.executemany("INSERT INTO parameters VALUES (?, ?, ?)", (
                (item["parameter_name"], json.dumps(item), vector.tobytes())
                for (item, _), vector in zip(records, vectors, strict=True)
            ))
    return len(paths)


def search(query, limit=5, wiki=WIKI):
    query = query.strip()
    if not query or not 1 <= limit <= 100:
        raise ValueError("Supply a query and a limit from 1 to 100")
    path = database(wiki)
    if not path.is_file():
        raise FileNotFoundError("Build the index with python -m src.parameter_search --build")
    with closing(connect(path)) as db:
        exact = db.execute("SELECT item FROM parameters WHERE name = ?", (query,)).fetchall()
        if exact:
            return [json.loads(row[0]) for row in exact[:limit]]
        vector = next(iter(encoder().query_embed(query))).tobytes()
        rows = db.execute(
            "SELECT item FROM parameters ORDER BY vec_distance_cosine(vector, ?), name LIMIT ?",
            (vector, limit),
        )
        return [json.loads(row[0]) for row in rows]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--build", action="store_true", help="Rebuild from the current wiki sheets")
    group.add_argument("query", nargs="?", help="Exact parameter name or engineering question")
    parser.add_argument("--limit", type=int, default=5)
    args = parser.parse_args()
    if args.build:
        print(f"Indexed {build()} parameter pages")
    else:
        print(json.dumps(search(args.query, args.limit), indent=2))
