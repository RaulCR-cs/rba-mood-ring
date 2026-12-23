"""How market rates moved from just before each release to shortly after it.

The figures come with RBA Research Discussion Paper 2023-04 by Hambur and Haque
(CC BY 4.0). The views in that paper are the authors' and not the RBA's.
"""
import io
import zipfile

import pandas as pd

URL = "/publications/rdp/2023/2023-04/rdp-2023-04-supplementary-information.zip"
MEMBER = "Input data/VAR data/pc_yield_simpler_shocks.csv"


def release_moves(zipped: bytes) -> pd.DataFrame:
    """date, move3m_bp, move2y_bp: the change in what markets expected over 3 months and 2 years."""
    with zipfile.ZipFile(io.BytesIO(zipped)) as z:
        raw = pd.read_csv(io.BytesIO(z.read(MEMBER)))
    return pd.DataFrame({"date": pd.to_datetime(raw.dates, format="%d/%m/%Y"),
                         "move3m_bp": (raw.m_3_surprise_raw * 100).round(2),
                         "move2y_bp": (raw.m_24_surprise_raw * 100).round(2)})
