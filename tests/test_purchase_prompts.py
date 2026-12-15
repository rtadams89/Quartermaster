import sqlite3
from pathlib import Path

from app import config
from tests.conftest import make_product, run_batch


def stocked(c, **over):
    p = make_product(c, cost_per_box=10, **over)
    code = f"0{p['id']:011d}"
    c.post(f"/api/products/{p['id']}/barcodes", json={"code": code})
    return p, code


def test_a_check_in_larger_than_recent_check_outs_asks_for_a_price(authed):
    c = authed
    p, code = stocked(c)
    first = run_batch(c, "in", [(code, 10)]).json()
    assert [(x["product_id"], x["boxes"]) for x in first["price_prompts"]] == [(p["id"], 10)]
    assert first["price_prompts"][0]["cost_per_box"] == 10 and first["price_prompts"][0]["single"] is False
    assert run_batch(c, "out", [(code, 4)]).json()["price_prompts"] == []
    assert run_batch(c, "in", [(code, 3)]).json()["price_prompts"] == []
    more = run_batch(c, "in", [(code, 6)]).json()
    assert [(x["product_id"], x["boxes"]) for x in more["price_prompts"]] == [(p["id"], 2)]


def test_a_return_of_what_was_checked_out_does_not_ask(authed):
    c = authed
    p, code = stocked(c)
    run_batch(c, "in", [(code, 10)])
    c.post(f"/api/products/{p['id']}/price", json={})
    run_batch(c, "out", [(code, 5)])
    assert run_batch(c, "in", [(code, 5)]).json()["price_prompts"] == []
    assert run_batch(c, "in", [(code, 6)]).json()["price_prompts"][0]["boxes"] == 1


def test_check_outs_and_unknown_codes_never_ask(authed):
    c = authed
    _, code = stocked(c)
    run_batch(c, "in", [(code, 5)])
    assert run_batch(c, "out", [(code, 2)]).json()["price_prompts"] == []
    assert run_batch(c, "in", [("036000291452", 3)]).json()["price_prompts"] == []


def test_a_flagged_product_waits_in_needs_details_until_it_is_priced(authed):
    c = authed
    p, code = stocked(c)
    run_batch(c, "in", [(code, 10)])
    need = c.get("/api/needs-details").json()
    assert [x["id"] for x in need["review"]] == [p["id"]] and need["count"] == 1
    assert c.get("/api/products").json()[0]["price_review_at"]
    done = c.put(f"/api/products/{p['id']}/price", json={"cost_per_box": 12.345}).json()
    assert done["cost_per_box"] == 12.35 and done["price_updated"] and done["price_review_at"] is None
    assert c.get("/api/needs-details").json()["review"] == []


def test_confirming_keeps_the_price_and_dismissing_leaves_it_alone(authed):
    c = authed
    p, code = stocked(c)
    other, other_code = stocked(c, name="Other")
    run_batch(c, "in", [(code, 5), (other_code, 5)])
    kept = c.put(f"/api/products/{p['id']}/price", json={}).json()
    assert kept["cost_per_box"] == 10 and kept["price_updated"] and kept["price_review_at"] is None
    assert c.delete(f"/api/products/{other['id']}/price-review").status_code == 200
    after = {x["id"]: x for x in c.get("/api/products").json()}[other["id"]]
    assert after["price_review_at"] is None and after["price_updated"] is not None
    assert c.put("/api/products/999/price", json={}).status_code == 404
    assert c.delete("/api/products/999/price-review").status_code == 404


def test_a_price_is_required_when_none_is_on_record(authed):
    c = authed
    p = make_product(c)
    assert c.put(f"/api/products/{p['id']}/price", json={}).status_code == 400
    assert c.put(f"/api/products/{p['id']}/price", json={"cost_per_box": -1}).status_code == 422


def test_editing_the_cost_by_hand_clears_the_flag(authed):
    c = authed
    p, code = stocked(c)
    run_batch(c, "in", [(code, 5)])
    body = {k: p[k] for k in ("caliber_id", "brand", "name", "bullet_weight_gr", "bullet_type", "rounds_per_box")}
    assert c.put(f"/api/products/{p['id']}", json={**body, "cost_per_box": 11}).json()["price_review_at"] is None


def test_old_price_lookup_settings_are_dropped_and_not_restored(authed, tmp_path):
    from sqlalchemy import text
    import app.db as db

    with db.engine.begin() as con:
        con.execute(text("INSERT INTO settings (key, value) VALUES ('price_api_key', 'x'), ('price_tax_percent', '8')"))
    db.upgrade_schema()
    with db.engine.begin() as con:
        assert con.execute(text("SELECT count(*) FROM settings WHERE key LIKE 'price\\_%' ESCAPE '\\'")).scalar() == 0
    backup = authed.get("/api/backup").content
    path = Path(config.DB_PATH).parent / "old.db"
    path.write_bytes(backup)
    con = sqlite3.connect(path)
    con.execute("INSERT INTO settings (key, value) VALUES ('price_per_minute', '5')")
    con.commit()
    con.close()
    assert authed.post("/api/restore", content=path.read_bytes()).status_code == 200
    with db.engine.begin() as conn:
        assert conn.execute(text("SELECT count(*) FROM settings WHERE key LIKE 'price\\_%' ESCAPE '\\'")).scalar() == 0
