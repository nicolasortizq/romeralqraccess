"""Tickets sold through the holiday WooCommerce product ("Entrada 1 de
enero"): valid only on the season's blackout dates."""

from datetime import date, datetime, timedelta

import pytest
from django.utils import timezone

from tickets.emails import send_ticket_email
from tickets.models import OnlineTicket, SeasonBlackoutDate
from tickets.qr import hash_code
from tickets.tests.conftest import make_online_ticket, make_season
from tickets.webhooks import create_ticket_from_order

GENERAL = 5896
HOLIDAY = 7001


@pytest.fixture(autouse=True)
def holiday_product(settings):
    settings.WOO_HOLIDAY_PRODUCT_IDS = frozenset({HOLIDAY})


def _order(*product_ids):
    return {
        "id": 9001,
        "status": "processing",
        "line_items": [{"product_id": p, "quantity": 1} for p in product_ids],
    }


def _ticket(**overrides):
    return make_online_ticket(code_hash=hash_code("VR1HOL"), **overrides)


def _lookup(client, key):
    return client.get("/api/v1/tickets/VR1HOL", headers={"X-Terminal-Key": key})


def _redeem(client, key):
    return client.post(
        "/api/v1/tickets/VR1HOL/redeem",
        data={"terminal": "Acceso 1", "redeemed_by": "cajero1"},
        content_type="application/json",
        headers={"X-Terminal-Key": key},
    )


def _block(ticket, days_from_today):
    day = timezone.localdate() + timedelta(days=days_from_today)
    SeasonBlackoutDate.objects.create(season=ticket.season, date=day)
    return day


@pytest.mark.django_db
@pytest.mark.parametrize(
    "products, expected",
    [([HOLIDAY], True), ([GENERAL], False), ([HOLIDAY, GENERAL], False), ([], False)],
    ids=["holiday", "general", "mixed", "no-lines"],
)
def test_order_product_decides_the_ticket_type(products, expected):
    make_season()
    ticket = create_ticket_from_order(_order(*products), send_email=False)
    ticket.refresh_from_db()
    assert ticket.holiday_only is expected


@pytest.mark.django_db
def test_holiday_ticket_is_redeemed_once_on_the_holiday(client, active_terminal_key):
    _block(_ticket(holiday_only=True), 0)

    assert _lookup(client, active_terminal_key).json()["display_status"] is None
    assert _redeem(client, active_terminal_key).status_code == 200
    assert _redeem(client, active_terminal_key).status_code == 409


@pytest.mark.django_db
def test_holiday_ticket_is_refused_before_the_holiday(client, active_terminal_key):
    day = _block(_ticket(holiday_only=True), 6)
    expected = f"Esta entrada es solo para el {day:%d-%m-%Y}."

    assert _lookup(client, active_terminal_key).json()["display_status"] == expected
    response = _redeem(client, active_terminal_key)
    assert response.status_code == 409
    assert response.json()["detail"] == expected
    assert OnlineTicket.objects.get().status == "VALID"


@pytest.mark.django_db
@pytest.mark.parametrize("days", [[-1], []], ids=["holiday-passed", "none-loaded"])
def test_holiday_ticket_is_refused_without_a_holiday_ahead(
    client, active_terminal_key, days
):
    ticket = _ticket(holiday_only=True)
    for offset in days:
        _block(ticket, offset)
    assert _redeem(client, active_terminal_key).status_code == 409


@pytest.mark.django_db
def test_general_ticket_still_works_on_a_normal_day(client, active_terminal_key):
    _block(_ticket(), 6)
    assert _redeem(client, active_terminal_key).status_code == 200


@pytest.mark.django_db
def test_holiday_email_names_only_the_holidays_after_purchase(mailoutbox):
    ticket = make_online_ticket(
        holiday_only=True,
        valid_until=date(2027, 2, 28),
        purchased_at=timezone.make_aware(datetime(2026, 12, 26, 14, 0)),
    )
    for day in (date(2026, 12, 25), date(2027, 1, 1)):
        SeasonBlackoutDate.objects.create(season=ticket.season, date=day)

    send_ticket_email(ticket, "VR1HOL")

    for body in (mailoutbox[0].alternatives[0][0], mailoutbox[0].body):
        assert "Solo el 1 de enero de 2027" in body
        assert "Toda la temporada" not in body
        assert "25 de diciembre" not in body
