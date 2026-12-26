"""Tickets sold through the "all days" WooCommerce product, which are also
valid on blackout dates (Dec 25 and Jan 1). General tickets are not."""

from datetime import date

import pytest
from django.utils import timezone

from tickets.emails import send_ticket_email
from tickets.models import OnlineTicket, SeasonBlackoutDate
from tickets.qr import hash_code
from tickets.tests.conftest import make_online_ticket, make_season
from tickets.webhooks import create_ticket_from_order

GENERAL = 5896
ALL_DAYS = 7001


@pytest.fixture(autouse=True)
def all_days_product(settings):
    settings.WOO_ALL_DAYS_PRODUCT_IDS = frozenset({ALL_DAYS})


def _line(product_id, quantity=1):
    return {
        "product_id": product_id,
        "name": "Entrada",
        "quantity": quantity,
        "price": "12000",
        "total": str(12000 * quantity),
    }


def _order(*lines, order_id=9001):
    return {
        "id": order_id,
        "number": str(order_id),
        "status": "processing",
        "total": "12000",
        "date_paid": "2026-12-26T10:00:00",
        "billing": {
            "first_name": "Ana", "last_name": "Soto", "email": "ana@example.com",
        },
        "line_items": list(lines),
    }


def _redeem(client, code, key):
    return client.post(
        f"/api/v1/tickets/{code}/redeem",
        data={"terminal": "Acceso 1", "redeemed_by": "cajero1"},
        content_type="application/json",
        headers={"X-Terminal-Key": key},
    )


@pytest.mark.django_db
@pytest.mark.parametrize(
    "lines, expected",
    [
        ([_line(ALL_DAYS, 3)], True),
        ([_line(GENERAL)], False),
        ([_line(ALL_DAYS), _line(GENERAL)], False),
        ([], False),
    ],
    ids=["all-days", "general", "mixed", "no-lines"],
)
def test_order_product_decides_blackout_validity(lines, expected):
    make_season()
    ticket = create_ticket_from_order(_order(*lines), send_email=False)
    ticket.refresh_from_db()
    assert ticket.valid_on_blackout_dates is expected


@pytest.mark.django_db
def test_without_configured_products_every_ticket_is_general(settings):
    settings.WOO_ALL_DAYS_PRODUCT_IDS = frozenset()
    make_season()
    ticket = create_ticket_from_order(_order(_line(ALL_DAYS)), send_email=False)
    assert ticket.valid_on_blackout_dates is False


@pytest.mark.django_db
def test_all_days_ticket_is_shown_and_redeemed_on_a_blackout_date(
    client, active_terminal_key
):
    ticket = make_online_ticket(
        code_hash=hash_code("VR1ALL"), valid_on_blackout_dates=True
    )
    SeasonBlackoutDate.objects.create(season=ticket.season, date=timezone.localdate())

    lookup = client.get(
        "/api/v1/tickets/VR1ALL", headers={"X-Terminal-Key": active_terminal_key}
    )
    assert lookup.json()["display_status"] is None

    assert _redeem(client, "VR1ALL", active_terminal_key).status_code == 200
    ticket.refresh_from_db()
    assert ticket.status == "REDEEMED"

    # Still redeemable only once.
    assert _redeem(client, "VR1ALL", active_terminal_key).status_code == 409


@pytest.mark.django_db
@pytest.mark.parametrize(
    "overrides",
    [{"status": "CANCELLED"}, {"valid_until": date(2020, 1, 31)}],
    ids=["cancelled", "expired"],
)
def test_all_days_ticket_keeps_the_other_rejections(
    client, active_terminal_key, overrides
):
    make_online_ticket(
        code_hash=hash_code("VR1ALL"), valid_on_blackout_dates=True, **overrides
    )
    assert _redeem(client, "VR1ALL", active_terminal_key).status_code == 409
    assert not OnlineTicket.objects.filter(status="REDEEMED").exists()


@pytest.mark.django_db
@pytest.mark.parametrize(
    "days, expected",
    [
        ([date(2027, 1, 1)], ", incluido el 1 de enero de 2027"),
        (
            [date(2026, 12, 25), date(2027, 1, 1)],
            ", incluidos los días 25 de diciembre de 2026 y 1 de enero de 2027",
        ),
    ],
    ids=["one-date", "two-dates"],
)
def test_all_days_email_says_blackout_dates_are_included(mailoutbox, days, expected):
    ticket = make_online_ticket(
        valid_until=date(2027, 2, 28), valid_on_blackout_dates=True
    )
    for day in days:
        SeasonBlackoutDate.objects.create(season=ticket.season, date=day)

    send_ticket_email(ticket, "VR1ALL")

    for body in (mailoutbox[0].alternatives[0][0], mailoutbox[0].body):
        assert f"28 de febrero de 2027{expected}" in body
        assert "no válida" not in body
