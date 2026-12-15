import sqlite3

from tests.conftest import make_product


def test_editing_a_products_cost_stamps_its_price_date(authed):
    c = authed
    p = make_product(c)
    assert p["price_updated"] is None
    body = {k: p[k] for k in ("caliber_id", "brand", "name", "bullet_weight_gr", "bullet_type", "rounds_per_box")}
    stamped = c.put(f"/api/products/{p['id']}", json={**body, "cost_per_box": 12.5}).json()
    assert stamped["price_updated"]
    assert c.put(f"/api/products/{p['id']}", json={**body, "cost_per_box": None}).json()["price_updated"] is None


def test_case_material_and_blank_are_saved_exported_and_imported(authed):
    c = authed
    plain = make_product(c)
    assert plain["case_material"] == "" and plain["is_blank"] is False
    p = make_product(c, name="Blanks", case_material="Brass", is_blank=True)
    csv_text = c.get("/api/export/products.csv").text
    assert csv_text.splitlines()[0].endswith(",case_material,blank") and ",Brass,yes" in csv_text
    r = c.post("/api/import/products", content=csv_text.encode()).json()
    assert (r["update"], r["unchanged"], r["error_count"]) == (0, 2, 0)
    edited = csv_text.replace(",Brass,yes", ",Steel,no")
    assert c.post("/api/import/products?apply=true", content=edited.encode()).status_code == 200
    after = {x["id"]: x for x in c.get("/api/products").json()}[p["id"]]
    assert after["case_material"] == "Steel" and after["is_blank"] is False
    assert c.post("/api/import/products", content=csv_text.replace(",Brass,yes", ",Brass,maybe").encode()).json()["error_count"] == 1
    bad = c.post("/api/import/products", content=csv_text.replace(",Brass,yes", ",Plastic,yes").encode()).json()
    assert bad["error_count"] == 1 and bad["errors"][0]["error"] == "case_material must be one of: Brass, Steel, Aluminum, Composite, Alloy"
    lower = c.post("/api/import/products?apply=true", content=csv_text.replace(",Brass,yes", ",ALLOY,yes").encode())
    assert lower.status_code == 200 and {x["id"]: x for x in c.get("/api/products").json()}[p["id"]]["case_material"] == "Alloy"


def test_case_material_must_be_one_of_the_listed_choices(authed):
    cal = authed.get("/api/calibers").json()[0]["id"]
    body = {"caliber_id": cal, "brand": "X", "name": "Y", "bullet_weight_gr": 115, "bullet_type": "FMJ", "rounds_per_box": 50}
    assert authed.post("/api/products", json={**body, "case_material": "Plastic"}).status_code == 422
    made = authed.post("/api/products", json={**body, "case_material": " composite "})
    assert made.status_code == 200 and made.json()["case_material"] == "Composite"
    assert authed.put(f"/api/products/{made.json()['id']}", json={**body, "case_material": ""}).json()["case_material"] == ""


def test_a_backup_from_before_case_material_and_blank_still_restores(authed, tmp_path):
    p = make_product(authed, name="Old", case_material="Brass", is_blank=True)
    src = tmp_path / "full.db"
    src.write_bytes(authed.get("/api/backup").content)
    con = sqlite3.connect(src)
    con.execute("ALTER TABLE products DROP COLUMN case_material")
    con.execute("ALTER TABLE products DROP COLUMN is_blank")
    con.commit()
    con.close()
    make_product(authed, name="Newer")
    assert authed.post("/api/restore", content=src.read_bytes()).status_code == 200
    prods = authed.get("/api/products").json()
    assert [x["name"] for x in prods] == ["Old"] and prods[0]["case_material"] == "" and prods[0]["is_blank"] is False


def test_startup_upgrade_adds_case_material_and_blank(tmp_path, monkeypatch):
    from sqlalchemy import create_engine, text
    import app.db as db

    eng = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    with eng.begin() as con:
        con.execute(text("CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT)"))
        con.execute(text("INSERT INTO products (id, name) VALUES (1, 'x')"))
    monkeypatch.setattr(db, "engine", eng)
    db.upgrade_schema()
    with eng.begin() as con:
        assert con.execute(text("SELECT case_material, is_blank FROM products")).one() == ("", 0)
