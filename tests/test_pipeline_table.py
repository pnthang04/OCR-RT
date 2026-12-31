import numpy as np
from layout_boxes import matched
from pipeline_table import mean, page_scores, resample


def test_missed_formula_only_lowers_the_strict_total():
    total, strict, *_ = page_scores(text=0.2, formulas=[1.0], n_formulas=2)
    assert np.isclose(total, 90)
    assert np.isclose(strict, 65)


def test_missing_table_is_zero_and_absent_parts_do_not_count():
    total, _, text, table, formula, order = page_scores(text=0.1, n_tables=1)
    assert np.allclose([total, text, table], [45, 90, 0])
    assert np.isnan(formula) and np.isnan(order)


def test_resampling_keeps_pages_of_one_document_together():
    weight = resample(["a", "a", "b"], 50)
    assert (weight[:, 0] == weight[:, 1]).all()
    assert (weight[:, 0] + weight[:, 2] == 2).all()
    assert np.isclose(mean(np.array([1.0, np.nan, 3.0])), 2)


def test_each_true_box_is_matched_once():
    box = [0, 0, 10, 10]
    assert matched([(0.9, box), (0.8, box)], [box]) == 1
    assert matched([(0.9, box)], [[20, 20, 30, 30]]) == 0
    assert matched([], [box]) == 0
