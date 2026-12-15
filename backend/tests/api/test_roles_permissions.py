from fastapi.testclient import TestClient


def test_roles_and_permissions_crud_and_nm(client: TestClient, auth_headers: dict):
    # Crear permiso nuevo
    perm_res = client.post(
        "/permission",
        headers=auth_headers,
        json={"name": "export_reports", "description": "Exportar reportes PDF"},
    )
    assert perm_res.status_code == 201
    perm_id = perm_res.json()["id"]

    # Crear rol nuevo
    role_res = client.post(
        "/role",
        headers=auth_headers,
        json={"name": "QA_LEAD", "description": "Líder de equipo QA"},
    )
    assert role_res.status_code == 201
    role_id = role_res.json()["id"]

    # Asignar permiso al rol (N:M RolePermission)
    assign_res = client.post(
        f"/role/{role_id}/permission/{perm_id}",
        headers=auth_headers,
    )
    assert assign_res.status_code == 200
    perms = [p["name"] for p in assign_res.json()["permissions"]]
    assert "export_reports" in perms

    # Quitar permiso del rol
    rem_res = client.delete(
        f"/role/{role_id}/permission/{perm_id}",
        headers=auth_headers,
    )
    assert rem_res.status_code == 200
    assert len(rem_res.json()["permissions"]) == 0

    # Usuarios del rol
    users_res = client.get(f"/role/{role_id}/user", headers=auth_headers)
    assert users_res.status_code == 200
    assert users_res.json() == []


def test_only_admin_can_delete_or_remove_permissions(
    client: TestClient,
    auth_headers: dict,
    auth_headers_regular: dict,
):
    # TESTER NO puede crear un permiso -> 403
    tester_create_perm = client.post(
        "/permission",
        headers=auth_headers_regular,
        json={"name": "tester_perm", "description": "No permitido"},
    )
    assert tester_create_perm.status_code == 403
    assert "ADMIN" in tester_create_perm.json()["detail"]

    # TESTER NO puede crear un rol -> 403
    tester_create_role = client.post(
        "/role",
        headers=auth_headers_regular,
        json={"name": "TESTER_ROLE_NEW", "description": "No permitido"},
    )
    assert tester_create_role.status_code == 403
    assert "ADMIN" in tester_create_role.json()["detail"]

    perm_res = client.post(
        "/permission",
        headers=auth_headers,
        json={"name": "temp_permission", "description": "Permiso temporal"},
    )
    assert perm_res.status_code == 201
    perm_id = perm_res.json()["id"]

    role_res = client.post(
        "/role",
        headers=auth_headers,
        json={"name": "TEMP_ROLE", "description": "Rol temporal"},
    )
    assert role_res.status_code == 201
    role_id = role_res.json()["id"]

    # TESTER NO puede asignar un permiso a un rol -> 403
    tester_assign = client.post(
        f"/role/{role_id}/permission/{perm_id}",
        headers=auth_headers_regular,
    )
    assert tester_assign.status_code == 403
    assert "ADMIN" in tester_assign.json()["detail"]

    assign_res = client.post(
        f"/role/{role_id}/permission/{perm_id}",
        headers=auth_headers,
    )
    assert assign_res.status_code == 200

    # TESTER NO puede quitar permisos de un rol -> 403
    tester_rem = client.delete(
        f"/role/{role_id}/permission/{perm_id}",
        headers=auth_headers_regular,
    )
    assert tester_rem.status_code == 403
    assert "ADMIN" in tester_rem.json()["detail"]

    # TESTER NO puede eliminar un permiso -> 403
    tester_del = client.delete(
        f"/permission/{perm_id}",
        headers=auth_headers_regular,
    )
    assert tester_del.status_code == 403
    assert "ADMIN" in tester_del.json()["detail"]

    # TESTER NO puede eliminar un rol -> 403
    tester_del_role = client.delete(
        f"/role/{role_id}",
        headers=auth_headers_regular,
    )
    assert tester_del_role.status_code == 403
    assert "ADMIN" in tester_del_role.json()["detail"]

    # ADMIN sí puede quitar el permiso del rol, eliminar el permiso y eliminar el rol
    admin_rem = client.delete(
        f"/role/{role_id}/permission/{perm_id}",
        headers=auth_headers,
    )
    assert admin_rem.status_code == 200
    assert admin_rem.json()["permissions"] == []

    admin_del = client.delete(
        f"/permission/{perm_id}",
        headers=auth_headers,
    )
    assert admin_del.status_code == 200

    not_found = client.get(f"/permission/{perm_id}", headers=auth_headers)
    assert not_found.status_code == 404

    admin_del_role = client.delete(
        f"/role/{role_id}",
        headers=auth_headers,
    )
    assert admin_del_role.status_code == 200

    role_not_found = client.get(f"/role/{role_id}", headers=auth_headers)
    assert role_not_found.status_code == 404
