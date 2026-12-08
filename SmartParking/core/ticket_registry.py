"""Lưu vé đang hoạt động để xác định loại vé khi xe rời bãi."""

from dataclasses import dataclass
from contextlib import contextmanager
from pathlib import Path
import sqlite3
from typing import Generator, Literal, cast


TicketType = Literal["day", "month"]


@dataclass(frozen=True)
class Ticket:
    ticket_id: int
    rfid: str
    plate: str
    ticket_type: TicketType


class TicketRegistry:
    def __init__(self, database_path: str | Path) -> None:
        self.database_path = str(Path(database_path).expanduser())
        if self.database_path == ":memory:":
            raise ValueError("TicketRegistry cần đường dẫn SQLite lưu bền.")
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS active_tickets (
                    ticket_id INTEGER PRIMARY KEY,
                    rfid TEXT NOT NULL UNIQUE,
                    plate TEXT NOT NULL UNIQUE,
                    ticket_type TEXT NOT NULL
                        CHECK (ticket_type IN ('day', 'month'))
                )
                """
            )

    def register(self, rfid: str, plate: str, ticket_type: TicketType) -> Ticket:
        normalized_rfid = rfid.strip().upper()
        normalized_plate = plate.strip().upper()
        if not normalized_rfid or not normalized_plate:
            raise ValueError("RFID và biển số không được để trống.")
        if ticket_type not in ("day", "month"):
            raise ValueError("Loại vé phải là 'day' hoặc 'month'.")
        try:
            with self._connection() as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO active_tickets (rfid, plate, ticket_type)
                    VALUES (?, ?, ?)
                    """,
                    (normalized_rfid, normalized_plate, ticket_type),
                )
        except sqlite3.IntegrityError as exc:
            raise ValueError(
                "RFID hoặc biển số đã có vé đang hoạt động."
            ) from exc
        if cursor.lastrowid is None:
            raise RuntimeError("SQLite không trả về mã vé vừa tạo.")
        return Ticket(
            ticket_id=cursor.lastrowid,
            rfid=normalized_rfid,
            plate=normalized_plate,
            ticket_type=ticket_type,
        )

    def find_by_rfid(self, rfid: str) -> Ticket | None:
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT ticket_id, rfid, plate, ticket_type
                FROM active_tickets
                WHERE rfid = ?
                """,
                (rfid.strip().upper(),),
            ).fetchone()
        return self._ticket_from_row(row)

    def find_by_plate(self, plate: str) -> Ticket | None:
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT ticket_id, rfid, plate, ticket_type
                FROM active_tickets
                WHERE plate = ?
                """,
                (plate.strip().upper(),),
            ).fetchone()
        return self._ticket_from_row(row)

    def remove(self, ticket_id: int) -> None:
        with self._connection() as connection:
            cursor = connection.execute(
                "DELETE FROM active_tickets WHERE ticket_id = ?",
                (ticket_id,),
            )
        if cursor.rowcount != 1:
            raise LookupError(f"Không tìm thấy vé đang hoạt động: {ticket_id}.")

    @contextmanager
    def _connection(self) -> Generator[sqlite3.Connection, None, None]:
        connection = sqlite3.connect(self.database_path)
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    @staticmethod
    def _ticket_from_row(row: tuple[object, ...] | None) -> Ticket | None:
        if row is None:
            return None
        ticket_id, rfid, plate, ticket_type = row
        return Ticket(
            ticket_id=int(ticket_id),
            rfid=str(rfid),
            plate=str(plate),
            ticket_type=cast(TicketType, ticket_type),
        )
