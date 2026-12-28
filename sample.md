# Python API reference

5 public definitions · 4 documented · 29 source lines

## above_average

Function · Line 5

```python
def above_average(scores: list[float]) -> list[float]
```

```
Return scores strictly above the mean, keeping their original order.
```

## Gradebook

Class · Line 13

```python
class Gradebook
```

```
Keep a set of scores for one course.
```

## Gradebook.record

Method · Line 19

```python
def record(self, score: float) -> None
```

```
Append a score to the gradebook.
```

## Gradebook.leaders

Method · Line 23

```python
def leaders(self) -> list[float]
```

Missing docstring.

## read_scores

Function · Line 27

```python
async def read_scores(stream) -> list[float]
```

```
Read one whitespace-separated line of scores from an async stream.
```
