from datetime import date, datetime
from typing import Literal, Optional
from uuid import UUID

from django.db import transaction
from django.utils import timezone
from ninja import Router, Schema
from ninja.errors import HttpError

from tickets.auth import TerminalKeyAuth
from tickets.models import OnlineTicket, SeasonBlackoutDate, TicketEvent
from tickets.qr import hash_code

router = Router(auth=TerminalKeyAuth())

# Human-readable reasons for each non-redeemable status, used in the 409
# response so the cashier screen can show why a code was rejected.
_NOT_REDEEMABLE_REASONS = {
    "REDEEMED": "Esta entrada ya fue canjeada.",
    "CANCELLED": "Esta entrada esta anulada.",
    "REFUNDED_AFTER_REDEMPTION": "Esta entrada fue reembolsada tras el canje.",
}

_DEFAULT_BLACKOUT_REASON = "Esta entrada no es valida hoy."


def _date_rejection(ticket, on_date) -> Optional[str]:
    """Why `ticket` cannot be used on `on_date` because of the season's
    blackout dates (e.g. Jan 1, sold at a higher price due to demand), or
    None if it can. A general ticket is refused on those dates; a holiday
    ticket is the opposite and only works on them."""
    dates = dict(
        SeasonBlackoutDate.objects.filter(season_id=ticket.season_id).values_list(
            "date", "reason"
        )
    )
    if ticket.holiday_only:
        if on_date in dates:
            return None
        upcoming = sorted(d for d in dates if d > on_date)
        if not upcoming:
            return "Esta entrada es solo para un festivo que ya pasó."
        return f"Esta entrada es solo para el {upcoming[0]:%d-%m-%Y}."
    if on_date not in dates:
        return None
    return dates[on_date] or _DEFAULT_BLACKOUT_REASON


class OnlineTicketLineOut(Schema):
    woo_product_id: int
    product_name: str
    quantity: int
    unit_price: int
    line_total: int


class OnlineTicketOut(Schema):
    """Mirrors the OnlineTicket schema in docs/api/openapi.yaml, plus the
    derived, read-only display_status field."""

    id: UUID
    woo_order_id: int
    woo_order_number: str
    buyer_name: str
    buyer_email: str
    people_count: int
    total_paid: int
    payment_method: str
    purchased_at: datetime
    season_id: int
    valid_until: date
    status: str
    redeemed_at: Optional[datetime] = None
    redeemed_by: Optional[str] = None
    invoice_status: str
    invoice_folio: Optional[str] = None
    source: str
    created_at: datetime
    updated_at: datetime
    lines: list[OnlineTicketLineOut]
    display_status: Optional[str] = None

    @staticmethod
    def resolve_display_status(obj) -> Optional[str]:
        # The stored status stays VALID until redemption or cancellation;
        # a ticket whose season has ended without being redeemed is still
        # VALID in the database but must no longer be presented as usable.
        if obj.status != "VALID":
            return None
        today = timezone.localdate()
        if today > obj.valid_until:
            return "fuera de temporada"
        blackout = _date_rejection(obj, today)
        if blackout is not None:
            return blackout
        return None


@router.get("/{code}", response=OnlineTicketOut)
def get_ticket_by_code(request, code: str):
    ticket = OnlineTicket.objects.filter(code_hash=hash_code(code)).first()
    if ticket is None:
        raise HttpError(404, "No existe ninguna entrada con ese código.")
    return ticket


class RedeemIn(Schema):
    terminal: str
    redeemed_by: str


@router.post("/{code}/redeem", response=OnlineTicketOut)
def redeem_ticket(request, code: str, payload: RedeemIn):
    code_hash = hash_code(code)
    with transaction.atomic():
        # select_for_update() takes a row lock held for the rest of this
        # transaction: a second concurrent request for the same code blocks
        # here until the first commits, then re-reads the now-REDEEMED row
        # under its own lock and gets 409 instead of racing past this check.
        ticket = (
            OnlineTicket.objects.select_for_update()
            .filter(code_hash=code_hash)
            .first()
        )
        if ticket is None:
            raise HttpError(404, "No existe ninguna entrada con ese código.")

        if ticket.status != "VALID":
            reason = _NOT_REDEEMABLE_REASONS.get(
                ticket.status, "Esta entrada no se puede canjear."
            )
            raise HttpError(409, reason)

        today = timezone.localdate()
        if today > ticket.valid_until:
            raise HttpError(409, "Esta entrada es de una temporada que ya terminó.")

        blackout = _date_rejection(ticket, today)
        if blackout is not None:
            raise HttpError(409, blackout)

        now = timezone.now()
        ticket.status = "REDEEMED"
        ticket.redeemed_at = now
        ticket.redeemed_by = payload.redeemed_by
        ticket.save(update_fields=["status", "redeemed_at", "redeemed_by", "updated_at"])

        TicketEvent.objects.create(
            ticket=ticket,
            event_type="canjeada",
            occurred_at=now,
            terminal=payload.terminal,
            detail={"redeemed_by": payload.redeemed_by},
        )

    return ticket


class InvoiceIn(Schema):
    status: Literal["ISSUED", "PENDING_REVIEW"]
    folio: Optional[str] = None


@router.post("/{code}/invoice", response=OnlineTicketOut)
def report_invoice(request, code: str, payload: InvoiceIn):
    ticket = OnlineTicket.objects.filter(code_hash=hash_code(code)).first()
    if ticket is None:
        raise HttpError(404, "No existe ninguna entrada con ese código.")

    if ticket.status != "REDEEMED":
        raise HttpError(409, "Solo se puede informar la boleta de una entrada ya canjeada.")

    now = timezone.now()
    with transaction.atomic():
        ticket.invoice_status = payload.status
        ticket.invoice_folio = payload.folio
        ticket.save(update_fields=["invoice_status", "invoice_folio", "updated_at"])

        event_type = "boleta emitida" if payload.status == "ISSUED" else "boleta pendiente"
        TicketEvent.objects.create(
            ticket=ticket,
            event_type=event_type,
            occurred_at=now,
            detail={"folio": payload.folio},
        )

    return ticket


@router.get("", response=list[OnlineTicketOut])
def search_tickets(
    request, order: Optional[str] = None, email: Optional[str] = None
):
    if not order and not email:
        raise HttpError(400, "Debe indicar order o email.")

    tickets = OnlineTicket.objects.all()
    if order:
        tickets = tickets.filter(woo_order_number=order)
    if email:
        tickets = tickets.filter(buyer_email=email)
    return tickets
