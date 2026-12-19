from uuid import uuid4

import pytest

from ..conftest import idem, slot

pytestmark = pytest.mark.asyncio


async def test_admin_can_create_equipment(admin):
    response = await admin.post("/equipment", json={"name": f"Projector-{uuid4().hex[:6]}"})
    assert response.status_code == 201
    assert response.json()["id"] > 0


async def test_user_can_list_equipment(admin, alice):
    name = f"Whiteboard-{uuid4().hex[:6]}"
    created = await admin.post("/equipment", json={"name": name})
    assert created.status_code == 201
    listed = await alice.get("/equipment")
    assert listed.status_code == 200
    assert any(item["name"] == name for item in listed.json())


async def test_admin_can_assign_equipment(admin, resource):
    equipment = await admin.post("/equipment", json={"name": f"VC-{uuid4().hex[:6]}"})
    assert equipment.status_code == 201
    response = await admin.put(f"/resources/{resource['id']}/equipment/{equipment.json()['id']}")
    assert response.status_code == 200


async def test_duplicate_equipment_assignment_is_conflict(admin, resource):
    equipment = await admin.post("/equipment", json={"name": f"Board-{uuid4().hex[:6]}"})
    eid = equipment.json()["id"]
    assert (await admin.put(f"/resources/{resource['id']}/equipment/{eid}")).status_code == 200
    duplicate = await admin.put(f"/resources/{resource['id']}/equipment/{eid}")
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "EQUIPMENT_ALREADY_ASSIGNED"


async def test_cannot_unassign_equipment_while_booking_active(admin, alice, resource):
    equipment = await admin.post("/equipment", json={"name": f"Screen-{uuid4().hex[:6]}"})
    eid = equipment.json()["id"]
    await admin.put(f"/resources/{resource['id']}/equipment/{eid}")
    booking = await alice.post("/bookings", json=slot(resource["id"]), headers=idem())
    assert booking.status_code == 201
    response = await admin.delete(f"/resources/{resource['id']}/equipment/{eid}")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "EQUIPMENT_IN_USE"


async def test_can_unassign_equipment_after_booking_cancelled(admin, alice, resource):
    equipment = await admin.post("/equipment", json={"name": f"Mic-{uuid4().hex[:6]}"})
    eid = equipment.json()["id"]
    await admin.put(f"/resources/{resource['id']}/equipment/{eid}")
    booking = await alice.post("/bookings", json=slot(resource["id"]), headers=idem())
    assert booking.status_code == 201
    await alice.post(f"/bookings/{booking.json()['id']}/cancel")
    response = await admin.delete(f"/resources/{resource['id']}/equipment/{eid}")
    assert response.status_code == 200


async def test_non_admin_cannot_create_equipment(alice):
    response = await alice.post("/equipment", json={"name": f"Nope-{uuid4().hex[:6]}"})
    assert response.status_code == 403
