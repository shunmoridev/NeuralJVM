import numpy as np

from .weights import Weights


def run(weights: Weights, n: int, budget: int = 4096) -> tuple[int, int]:
    """Return the integer result and number of recurrent steps up to the halt signal."""
    state = weights.start + n * weights.seed
    keys = np.empty((budget, weights.key.shape[1]))
    values = np.empty(budget)
    for t in range(budget):
        keys[t] = state @ weights.key
        values[t] = state @ weights.value
        scores = keys[:t + 1] @ (state @ weights.query)
        # Equal keys are successive writes to one local. The newest write wins.
        index = t - np.argmax(scores[::-1])
        hidden = state + values[index] * weights.output
        state = hidden + (np.maximum(hidden @ weights.gate, 0) * (hidden @ weights.up)) @ weights.down
        if state @ weights.stop == 1:
            return int(state @ weights.result), t + 1
    raise RuntimeError(f"No halt in {budget} steps")
