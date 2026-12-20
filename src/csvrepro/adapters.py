"""Optional trusted pandas adapter with default reader options."""


def pandas_reader(path):
    import pandas as pd

    return pd.read_csv(path)
