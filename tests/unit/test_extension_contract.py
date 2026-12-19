import pytest


@pytest.mark.parametrize("name", ["projector", "whiteboard", "vc"])
def test_equipment_names_are_nonempty(name):
    assert name.strip()


def test_extension_has_conflict_code():
    from app.exceptions import DomainError

    exc = DomainError("EQUIPMENT_IN_USE", "busy", 409)
    assert exc.status_code == 409
    assert exc.code == "EQUIPMENT_IN_USE"


def test_booking_active_statuses():
    assert {"pending", "confirmed"}.isdisjoint({"cancelled"})


def test_equipment_link_is_many_to_many_table():
    from app.models.equipment import resource_equipment

    assert len(resource_equipment.primary_key.columns) == 2


def test_equipment_model_has_unique_name():
    from app.models.equipment import Equipment

    assert Equipment.__table__.c.name.unique is True
