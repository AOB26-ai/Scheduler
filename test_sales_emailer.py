from pathlib import Path
import pytest

import scheduler_2


def test_compute_metrics_normal():
    rows = [
        {
            "item_name": "Maize Flour 2kg",
            "quantity_sold": 10,
            "unit_price": 200.0,
            "remaining_stock": 15,  # below threshold 20
        },
        {
            "item_name": "Sugar 1kg",
            "quantity_sold": 5,
            "unit_price": 180.0,
            "remaining_stock": 40,  # above threshold 25
        },
    ]
    metrics = scheduler_2.compute_metrics(rows)
    assert metrics["total_revenue"] == 2900.0
    assert metrics["num_transactions"] == 2
    assert metrics["top_selling_item"] == "Maize Flour 2kg"
    assert len(metrics["low_stock_items"]) == 1
    assert metrics["low_stock_items"][0]["item"] == "Maize Flour 2kg"


def test_compute_metrics_empty():
    metrics = scheduler_2.compute_metrics([])
    assert metrics["total_revenue"] == 0.0
    assert metrics["num_transactions"] == 0
    assert metrics["top_selling_item"] == "N/A"
    assert metrics["low_stock_items"] == []


def test_read_sales_invalid_number(tmp_path: Path):
    bad_csv = tmp_path / "sales.csv"
    bad_csv.write_text(
        "item_name,quantity_sold,unit_price,remaining_stock\n"
        "Sugar 1kg,not_a_number,180,10\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        scheduler_2.read_sales(bad_csv)