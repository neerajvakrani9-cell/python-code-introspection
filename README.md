# Python Code Introspection

A FastAPI prototype that turns a Python module into a Markdown README. It uses Python’s `inspect` module to collect function source and asks Llama 3.2, running through Ollama, to draft the documentation.

> [!WARNING]
> For isolated experiments with trusted files only. The server [imports and reloads the module](main.py#L25-L36), so top-level code runs. Keep the service off public networks and use a disposable working directory.

## What reaches the model?

Consider a file named `scores.py` with one imported function and one function of its own.

```python
from statistics import mean

def above_average(scores: list[float]) -> list[float]:
    if not scores:
        return []
    cutoff = mean(scores)
    return [score for score in scores if score > cutoff]
```

The [selection logic](main.py#L38-L43) keeps `above_average` because it belongs to `scores`. It skips `mean` because that function belongs to `statistics`. The model sees the call to `mean(scores)` inside the function body.

A useful draft would explain that **ties are excluded**. For `[2, 4, 6]`, the average is `4` and the result is `[6]`. An empty list returns `[]`. These examples give a reviewer something concrete to check against the generated text.

## From file to README

| Step | Implementation |
| --- | --- |
| Upload | The [browser form](index.html#L33-L39) sends a `.py` file to `POST /generate-readme`. |
| Generate | The [prompt](main.py#L48-L56) pairs each selected name with its source and asks Ollama to explain the function and its parameters. |
| Download | [FastAPI](main.py#L58-L68) returns the Markdown draft. The [browser](index.html#L41-L59) downloads it as `scores_README.md`. |

## Where context gets lost

The selector works at module level. Class methods and module constants can affect a function’s behavior without appearing in the prompt. Review the draft against the original file before using it.
