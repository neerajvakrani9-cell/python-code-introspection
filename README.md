# Python Code Introspection

**Find the public API of a Python file without running it.** Explore signatures, jump to definitions and spot missing docstrings. Export a portable HTML report, a Markdown reference or structured JSON using only the Python standard library.

[Interactive sample](index.html) · [Sample input](sample.py) · [Generated Markdown](sample.md) · [Parser](inventory.py) · [Tests](test_inventory.py)

![API explorer showing five public definitions and 80 percent docstring coverage for a sample gradebook](explorer.png)

## Try the example

Download [index.html](index.html) with GitHub’s **Download raw file** button and open it locally. Select **Missing docs only** to find `Gradebook.leaders` on line 23. Switch to **Markdown** to inspect the full reference. The sample report works offline.

The [example module](sample.py) has five public definitions and four docstrings. Its `above_average` function calls an imported helper, `statistics.mean`. The outline includes the function defined here and skips the imported helper. Coverage counts the presence of docstrings and says nothing about their accuracy.

## Analyze a module

Use Python 3.11 or newer from the repository root. The command writes to standard output.

```sh
python inventory.py sample.py
python inventory.py sample.py --format json
python inventory.py sample.py --format html > report.html
```

Open `report.html` to search and filter your own module. Pick a new output name to preserve existing reports. Check annotations and docstrings before sharing a report, as they may contain private information.

## How it works

| Stage | Design choice |
| --- | --- |
| Parse | [inventory.py](inventory.py) reads up to 128 KiB of UTF-8 source and parses its syntax tree. It never imports the uploaded file. |
| Select | Public top-level functions, async functions, classes and their direct public methods appear in source order. Names beginning with an underscore are excluded. |
| Describe | Each entry includes a line number, normalized signature and first docstring line. Default values appear as `...`. Method names include their class. |
| Render | HTML treats source text as data. Markdown uses fenced blocks for signatures and excerpts. JSON exposes the same data for other tools. |
| Explain | Optional Llama 3.2 notes use the extracted outline and summaries. Review these separately from the static facts. |

The parser stops at 12,000 syntax nodes, 200 public definitions or a 256-character qualified name. Dynamic attributes, conditional definitions, inherited methods and runtime decorator effects are outside its scope. Static parsing still consumes resources. Use this as a local developer tool.

## Optional web interface

Use an isolated Python environment. The [FastAPI app](main.py) serves the explorer and handles a single file per request.

```sh
python -m pip install -r requirements.txt
python main.py
```

Open [127.0.0.1:8000](http://127.0.0.1:8000) and choose **Inspect a file**. The web app reads the uploaded bytes without using the client filename as a path. Keep the server on loopback.

| Endpoint | Response |
| --- | --- |
| `GET /` | Interactive explorer with the sample loaded |
| `POST /inspect` | JSON outline and Markdown |
| `POST /generate-readme` | Downloadable `README.md` |

Both POST routes take a multipart field called `file`. Static mode is the default. For optional notes, run Ollama locally with `llama3.2` available and choose the notes checkbox, pass `--notes` to the CLI, or append `?notes=true` to a POST route. This sends the outline to `127.0.0.1:11434`. A model failure returns an explicit error. Retry in static mode to work without a model.

## Tests

```sh
python -m unittest -v
```

Core tests need no dependencies. To include HTTP tests, install the web requirements and `httpx` in the same environment. The suite checks that top-level statements stay inert, malformed inputs produce bounded errors, model calls are opt-in and example exports match the checked-in files. Model tests use a stub.
