def test_end_to_end_api(client):
    # 1. Health & Dashboard
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    dash = client.get("/api/dashboard")
    assert dash.status_code == 200
    dash_data = dash.json()
    assert dash_data["total_vehicles"] == 160
    assert dash_data["aging_vehicles_count"] > 0
    assert len(dash_data["top_attention_vehicles"]) == 5
    assert dash_data["model_mae"] > 0

    # Location + category filter
    filtered_dash = client.get("/api/dashboard?location=Metro%20North&category=SUV")
    assert filtered_dash.status_code == 200
    assert 0 < filtered_dash.json()["total_vehicles"] < 160

    # 2. Inventory search, risk filter, and sorting
    vehicles = client.get("/api/vehicles?search=INV-1024")
    assert vehicles.status_code == 200
    assert len(vehicles.json()) == 1

    crit = client.get("/api/vehicles?risk_level=Critical&sort_by=days_in_inventory&sort_dir=desc")
    assert crit.status_code == 200
    crit_rows = crit.json()
    assert len(crit_rows) > 0
    assert all(r["risk_level"] == "Critical" for r in crit_rows)

    suv_pending = client.get("/api/vehicles?category=SUV&investigation_status=Action%20Pending")
    assert suv_pending.status_code == 200
    assert all(
        r["category"] == "SUV" and r["investigation_status"] == "Action Pending"
        for r in suv_pending.json()
    )

    # 3. Vehicle Investigation & AI Explanation (Curated Scenarios)
    inv = client.get("/api/vehicles/INV-1024/investigation")
    assert inv.status_code == 200
    inv_data = inv.json()
    assert len(inv_data["signals"]) == 4
    assert inv_data["vehicle"]["photo_count"] == 5
    assert inv_data["vehicle"]["low_brightness_count"] > 0

    exp = client.get("/api/vehicles/INV-1024/explanation")
    assert exp.status_code == 200
    exp_data = exp.json()
    assert "INV-1024" in exp_data["headline"]
    assert len(exp_data["contributing_signals"]) >= 2
    assert len(exp_data["prioritized_next_steps"]) >= 1

    # Healthy baseline INV-1088
    healthy_inv = client.get("/api/vehicles/INV-1088/investigation")
    assert healthy_inv.status_code == 200
    assert healthy_inv.json()["vehicle"]["risk_level"] == "Low"

    # 4. Action Centre workflow (Create + Update + Persist)
    created = client.post(
        "/api/recommendations",
        json={
            "vehicle_id": "INV-1024",
            "action_type": "Review vehicle pricing",
            "priority": "High",
            "reason": "Pytest verification recommendation",
            "assigned_to": "Sarah Jenkins (Pricing Lead)",
        },
    )
    assert created.status_code == 201
    rec_id = created.json()["id"]

    updated = client.patch(
        f"/api/recommendations/{rec_id}",
        json={"status": "Approved", "notes": "Approved during pytest check"},
    )
    assert updated.status_code == 200
    assert updated.json()["status"] == "Approved"

    veh_after_approve = client.get("/api/vehicles/INV-1024")
    assert veh_after_approve.status_code == 200
    assert veh_after_approve.json()["investigation_status"] == "Action Taken"

    # 5. Analytics & CSV Export
    analytics = client.get("/api/analytics")
    assert analytics.status_code == 200
    an_data = analytics.json()
    assert an_data["model_info"]["train_size"] == 192
    assert an_data["model_info"]["test_size"] == 48
    assert len(an_data["model_info"]["feature_importances"]) > 0

    csv_export = client.get("/api/analytics/export")
    assert csv_export.status_code == 200
    assert "Vehicle ID" in csv_export.text
    assert "INV-1024" in csv_export.text

    # 6. CSV Upload endpoint
    sample_csv = (
        "id,make,model,year,mileage,category,dealership_location,listed_price,comparable_market_median,days_in_inventory\n"
        "INV-9001,Toyota,RAV4,2023,22000,SUV,Metro North,31500,29500,38\n"
    )
    upload = client.post(
        "/api/data/upload",
        files={"file": ("test_upload.csv", sample_csv.encode("utf-8"), "text/csv")},
    )
    assert upload.status_code == 200
    assert upload.json()["rows_processed"] == 1
    assert upload.json()["vehicles_added"] == 1

    uploaded_veh = client.get("/api/vehicles/INV-9001")
    assert uploaded_veh.status_code == 200
    assert uploaded_veh.json()["predicted_days_to_sell"] > 0


def test_not_found_and_csv_validation_errors(client):
    assert client.get("/api/vehicles/INV-DOES-NOT-EXIST").status_code == 404
    assert client.get("/api/vehicles/INV-DOES-NOT-EXIST/investigation").status_code == 404
    assert client.patch("/api/recommendations/999999", json={"status": "Approved"}).status_code == 404

    bad_ext = client.post(
        "/api/data/upload",
        files={"file": ("inventory.txt", b"id,make\n1,Toyota\n", "text/plain")},
    )
    assert bad_ext.status_code == 400

    missing_cols = client.post(
        "/api/data/upload",
        files={"file": ("missing.csv", b"id,make\nINV-99,Toyota\n", "text/csv")},
    )
    assert missing_cols.status_code == 400
    assert "missing required columns" in missing_cols.json()["detail"].lower()

    empty_csv = client.post(
        "/api/data/upload",
        files={
            "file": (
                "empty.csv",
                b"id,make,model,year,mileage,category,dealership_location,listed_price,comparable_market_median,days_in_inventory\n",
                "text/csv",
            )
        },
    )
    assert empty_csv.status_code == 400
