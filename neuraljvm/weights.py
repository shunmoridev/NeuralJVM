from typing import NamedTuple

import numpy as np


class Weights(NamedTuple):
    start: np.ndarray
    seed: np.ndarray
    query: np.ndarray
    key: np.ndarray
    value: np.ndarray
    output: np.ndarray
    gate: np.ndarray
    up: np.ndarray
    down: np.ndarray
    stop: np.ndarray
    result: np.ndarray

    def save(self, path):
        np.savez(path, **self._asdict())

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as data:
            if set(data.files) != set(cls._fields):
                raise ValueError("Unexpected NeuralJVM weight names")
            return cls(**{name: data[name] for name in cls._fields})
