from fastapi.testclient import TestClient


def test_create_list_search_and_filter_bugs(
    client: TestClient,
    auth_headers_regular: dict,
):
    me_res = client.get("/user/me/id", headers=auth_headers_regular)
    my_id = me_res.json()["id"]

    # Crear bug crítico (severidad 5, abierto)
    b1 = client.post(
        "/bug",
        headers=auth_headers_regular,
        json={
            "title": "Fallo crítico en pasarela de checkout",
            "description": "El webhook rechaza firmas válidas.",
            "module": "Checkout",
            "severity": 5,
            "is_resolved": False,
        },
    )
    assert b1.status_code == 201
    bug_id = b1.json()["id"]

    # Crear bug menor ya resuelto
    b2 = client.post(
        "/bug",
        headers=auth_headers_regular,
        json={
            "title": "Icono desalineado en barra lateral",
            "description": "Padding de 4px faltante.",
            "module": "UI",
            "severity": 2,
            "is_resolved": True,
        },
    )
    assert b2.status_code == 201

    # Verificar que el reporter_id se tomó automáticamente del token JWT del usuario logueado
    detail_res = client.get(f"/bug/{bug_id}", headers=auth_headers_regular)
    assert detail_res.status_code == 200
    detail = detail_res.json()
    assert detail["reporter_id"] == my_id
    assert detail["reporter"]["name"] == "QA Tester Uno"

    # Listado general
    list_res = client.get("/bug", headers=auth_headers_regular)
    assert list_res.status_code == 200
    assert len(list_res.json()) == 2

    # Búsqueda por título
    search_res = client.get("/bug/search/checkout", headers=auth_headers_regular)
    assert search_res.status_code == 200
    assert len(search_res.json()) == 1

    # Filtro de bugs críticos abiertos (/bug/filter/critical)
    crit_res = client.get("/bug/filter/critical", headers=auth_headers_regular)
    assert crit_res.status_code == 200
    assert len(crit_res.json()) == 1
    assert crit_res.json()[0]["severity"] == 5


def test_update_and_delete_bug_permissions(
    client: TestClient,
    auth_headers: dict,
    auth_headers_regular: dict,
):
    created = client.post(
        "/bug",
        headers=auth_headers_regular,
        json={
            "title": "Timeout en consulta de reportes",
            "description": "Demora más de 10s.",
            "module": "Reportes",
            "severity": 4,
            "is_resolved": False,
        },
    )
    bug_id = created.json()["id"]

    # TESTER puede actualizar un bug (tiene update_bugs)
    upd_res = client.patch(
        f"/bug/{bug_id}",
        headers=auth_headers_regular,
        json={
            "title": "Timeout en consulta de reportes (Resuelto)",
            "description": "Se agregó índice en base de datos.",
            "module": "Reportes",
            "severity": 4,
            "is_resolved": True,
        },
    )
    assert upd_res.status_code == 200

    # TESTER NO puede borrar bugs (no tiene delete_bugs -> 403)
    del_forbidden = client.delete(f"/bug/{bug_id}", headers=auth_headers_regular)
    assert del_forbidden.status_code == 403
    assert "delete_bugs" in del_forbidden.json()["detail"]

    # ADMIN sí puede borrar bugs
    del_ok = client.delete(f"/bug/{bug_id}", headers=auth_headers)
    assert del_ok.status_code == 200

    not_found = client.get(f"/bug/{bug_id}", headers=auth_headers)
    assert not_found.status_code == 404


def test_upload_bug_screenshot_and_attach(
    client: TestClient,
    auth_headers_regular: dict,
):
    from pathlib import Path

    # Sin token -> 401
    unauth = client.post(
        "/bug/screenshot",
        files={"file": ("cap.png", b"\x89PNG\r\n\x1a\nfake", "image/png")},
    )
    assert unauth.status_code == 401

    # Formato no permitido -> 400
    bad_type = client.post(
        "/bug/screenshot",
        headers=auth_headers_regular,
        files={"file": ("nota.txt", b"hola", "text/plain")},
    )
    assert bad_type.status_code == 400

    # Archivo vacío -> 400
    empty_file = client.post(
        "/bug/screenshot",
        headers=auth_headers_regular,
        files={"file": ("vacio.png", b"", "image/png")},
    )
    assert empty_file.status_code == 400

    # Subida válida PNG -> 201 y se sirve desde /uploads/screenshots/...
    png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
    upload_res = client.post(
        "/bug/screenshot",
        headers=auth_headers_regular,
        files={"file": ("captura.png", png_bytes, "image/png")},
    )
    assert upload_res.status_code == 201
    screenshot_url = upload_res.json()["screenshot_url"]
    assert screenshot_url.startswith("/uploads/screenshots/")
    assert screenshot_url.endswith(".png")

    try:
        # Verificar que el archivo estático es accesible por HTTP
        static_res = client.get(screenshot_url)
        assert static_res.status_code == 200
        assert static_res.content == png_bytes

        # Crear bug adjuntando la captura y verificar que vuelva en el detalle
        created = client.post(
            "/bug",
            headers=auth_headers_regular,
            json={
                "title": "Error visual en modal de pago",
                "description": "Adjunto captura del botón cortado.",
                "project": "E-Commerce Web",
                "module": "Checkout",
                "severity": 3,
                "is_resolved": False,
                "screenshot_url": screenshot_url,
            },
        )
        assert created.status_code == 201
        bug_id = created.json()["id"]

        detail = client.get(f"/bug/{bug_id}", headers=auth_headers_regular)
        assert detail.status_code == 200
        assert detail.json()["screenshot_url"] == screenshot_url
    finally:
        # Limpiar el archivo temporal de prueba del disco
        file_path = Path(__file__).resolve().parents[2] / screenshot_url.lstrip("/")
        if file_path.exists():
            file_path.unlink()
