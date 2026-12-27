"""Check held-out test separation and archived stress errors without external files."""
import json
from pathlib import Path
import numpy as np


def test_sand_holdouts():
    data = json.loads((Path(__file__).resolve().parents[1]/'reports/sand.json').read_text())
    for kind, count in [('plate',2), ('shear',4)]:
        rows = data[kind]
        ids = {r['test'] for r in rows}
        assert len(ids) == len(rows) == count
        for row in rows:
            assert row['test'] not in row['train']
            if kind == 'shear':
                assert set(row['train']) == ids - {row['test']}
            else:
                assert ids.isdisjoint(row['train'])
                assert row['fit']['rmse_kPa'] < row['default']['rmse_kPa']
            for model in ([row] if kind == 'shear' else [row['fit'],row['default']]):
                error = np.array(model['prediction_kPa']) - row['measured_kPa']
                assert error.size > 10
                np.testing.assert_allclose([np.sqrt(np.mean(error**2)), np.abs(error).mean(),error.mean()],
                                           [model['rmse_kPa'],model['mae_kPa'],model['bias_kPa']])
