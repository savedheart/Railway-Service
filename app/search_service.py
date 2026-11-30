from datetime import date, timedelta
from app.database import DB_PATH, get_connection

class SearchService:
    def __init__(self, db_path=DB_PATH):
        self._db_path = db_path

    def search_trips(self, departure_station: str, arrival_station: str, travel_date: str, carriage_type: str = None):
        selected_date = date.fromisoformat(travel_date)
        next_date = selected_date + timedelta(days=1)

        query = """
            SELECT
                t.id AS trip_id,
                tr.number AS train_number,
                tr.name AS train_name,
                t.departure_station,
                t.arrival_station,
                t.departure_time,
                t.arrival_time,
                COUNT(s.id) AS available_seats,
                MIN(s.price) AS min_price
            FROM trips t
            JOIN trains tr ON t.train_id = tr.id
            JOIN carriages c ON c.trip_id = t.id
            JOIN seats s ON s.carriage_id = c.id
            WHERE t.departure_station = ?
                AND t.arrival_station = ?
                AND t.departure_time >= ?
                AND t.departure_time < ?
                AND s.status = 'free'
        """

        params = [departure_station.strip(), arrival_station.strip(), selected_date.isoformat(), next_date.isoformat()]

        if carriage_type is not None:
            query += " AND c.type = ?"
            params.append(carriage_type)

        query += """
            GROUP BY t.id
            ORDER BY t.departure_time
        """

        with get_connection(self._db_path) as connection:
            rows = connection.execute(query, params).fetchall()
            return [dict(row) for row in rows]

    def find_available_seats(self, trip_id: int, carriage_type: str = None):
        query = """
            SELECT
                s.id AS seat_id,
                c.number AS carriage_number,
                c.type AS carriage_type,
                s.number AS seat_number,
                s.price,
                s.status
            FROM seats s
            JOIN carriages c ON s.carriage_id = c.id
            WHERE c.trip_id = ?
                AND s.status = 'free'
        """

        params = [trip_id]

        if carriage_type is not None:
            query += " AND c.type = ?"
            params.append(carriage_type)

        query += " ORDER BY c.number, s.number"

        with get_connection(self._db_path) as connection:
            rows = connection.execute(query, params).fetchall()
            return [dict(row) for row in rows]