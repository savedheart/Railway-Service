const searchForm = document.getElementById("search-form");
const tripsContainer = document.getElementById("trips");
const seatsPanel = document.getElementById("seats-panel");
const seatsContainer = document.getElementById("seats");
const message = document.getElementById("message");

const reservationPanel = document.getElementById("reservation-panel");
const reservationInfo = document.getElementById("reservation-info");
const releaseButton = document.getElementById("release-button");

let selectedTrip = null;
let selectedCarriageType = "";
let reservedSeat = null;
let reservationPending = false;

const carriageTypes = {
    coupe: "Купе",
    platzkart: "Плацкарт",
    lux: "Люкс"
};

function showMessage(text, error = false) {
    message.textContent = text;
    message.classList.toggle("error", error);
}

function formatPrice(price) {
    return (price / 100).toFixed(2) + " грн";
}

function createElement(tag, text, className = "") {
    const element = document.createElement(tag);

    element.textContent = text;
    element.className = className;

    return element;
}

async function request(url, options = {}) {
    const response = await fetch(url, options);
    const data = await response.json();

    if (!response.ok) {
        throw new Error(typeof data.detail === "string" ? data.detail : "Некоректні параметри запиту");
    }

    return data;
}

searchForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    tripsContainer.replaceChildren();
    seatsPanel.hidden = true;

    selectedTrip = null;

    const departure = document.getElementById("departure").value.trim();
    const arrival = document.getElementById("arrival").value.trim();
    const travelDate = document.getElementById("travel-date").value;
    const carriageType = document.getElementById("carriage-type").value;

    if (!departure || !arrival || !travelDate) {
        showMessage("Заповніть усі необхідні поля.", true);
        return;
    }

    const params = new URLSearchParams({
        departure_station: departure,
        arrival_station: arrival,
        travel_date: travelDate
    });

    if (carriageType) {
        params.append("carriage_type", carriageType);
    }

    try {
        const trips = await request("/trips?" + params);

        if (trips.length === 0) {
            showMessage("За заданими параметрами рейсів не знайдено.");
            return;
        }

        showMessage(`Знайдено рейсів: ${trips.length}`);

        renderTrips(trips, carriageType);

    } catch (error) {
        showMessage(error.message, true);
    }
});

function renderTrips(trips, carriageType) {
    trips.forEach(trip => {
        const card = createElement("article", "", "panel trip");

        const info = document.createElement("div");

        info.append(
            createElement("h3", `${trip.train_number} — ${trip.train_name}`),
            createElement("p", `Відправлення: ${trip.departure_time.replace("T", " ")}`),
            createElement("p", `Прибуття: ${trip.arrival_time.replace("T", " ")}`),
            createElement("p", `Доступних місць: ${trip.available_seats}`)
        );

        const actions = document.createElement("div");

        const button = createElement("button", "Переглянути місця");

        button.addEventListener("click", () => loadSeats(trip.trip_id, carriageType));

        actions.append(
            createElement("div", `Від ${formatPrice(trip.min_price)}`, "price"),
            button
        );

        card.append(info, actions);
        tripsContainer.append(card);
    });
}

async function loadSeats(tripId, carriageType) {
    selectedTrip = tripId;
    selectedCarriageType = carriageType;

    const params = new URLSearchParams();

    if (carriageType) {
        params.append("carriage_type", carriageType);
    }

    try {
        const seats = await request(`/trips/${tripId}/seats?${params}`);

        seatsContainer.replaceChildren();
        seatsPanel.hidden = false;

        if (seats.length === 0) {
            seatsContainer.textContent = "Доступних місць немає.";
            return;
        }

        renderSeats(seats);

    } catch (error) {
        showMessage(error.message, true);
    }
}

function renderSeats(seats) {
    const carriages = {};

    seats.forEach(seat => {
        const key = `${seat.carriage_number}_${seat.carriage_type}`;

        if (!carriages[key]) {
            carriages[key] = [];
        }

        carriages[key].push(seat);
    });

    Object.values(carriages).forEach(carriageSeats => {
        const firstSeat = carriageSeats[0];

        const carriage = createElement("div", "", "carriage");

        const title = createElement("h3", `Вагон №${firstSeat.carriage_number} — ${carriageTypes[firstSeat.carriage_type]}`);

        const price = createElement("p", `Вартість: ${formatPrice(firstSeat.price)}`);

        const grid = createElement("div", "", "seat-grid");

        carriageSeats.forEach(seat => {
            const button = createElement("button", `№${seat.seat_number}`, "seat");

            button.addEventListener("click", () => reserveSeat(seat));

            grid.append(button);
        });

        carriage.append(title, price, grid);
        seatsContainer.append(carriage);
    });
}

async function reserveSeat(seat) {
    if (reservedSeat || reservationPending) {
        showMessage("Спочатку завершіть поточне резервування.", true);
        return;
    }

    reservationPending = true;

    try {
        await request(`/seats/${seat.seat_id}/block`, {
            method: "POST"
        });

        reservedSeat = seat;

        reservationInfo.textContent = `Вагон №${seat.carriage_number}, місце №${seat.seat_number}, вартість ${formatPrice(seat.price)}`;

        reservationPanel.hidden = false;

        showMessage("Місце успішно заблоковано.");

        await loadSeats(selectedTrip, selectedCarriageType);

    } catch (error) {
        showMessage(error.message, true);

        if (selectedTrip !== null) {
            await loadSeats(selectedTrip, selectedCarriageType);
        }

    } finally {
        reservationPending = false;
    }
}

releaseButton.addEventListener("click", async () => {
    if (!reservedSeat || reservationPending) {
        return;
    }

    reservationPending = true;
    releaseButton.disabled = true;

    try {
        await request(`/seats/${reservedSeat.seat_id}/release`, {
            method: "POST"
        });

        reservedSeat = null;
        reservationPanel.hidden = true;

        showMessage("Блокування місця успішно скасовано.");

        if (selectedTrip !== null) {
            await loadSeats(selectedTrip, selectedCarriageType);
        }

    } catch (error) {
        showMessage(error.message, true);

    } finally {
        reservationPending = false;
        releaseButton.disabled = false;
    }
});
let cashierToken = null;

const cashierLoginForm = document.getElementById("cashier-login-form");
const refundForm = document.getElementById("refund-form");
const dailyReportForm = document.getElementById("daily-report-form");
const cashierMessage = document.getElementById("cashier-message");
const reportResult = document.getElementById("daily-report-result");

async function cashierRequest(url, options = {}) {
    const headers = {...(options.headers || {})};
    if (cashierToken) headers["X-Auth-Token"] = cashierToken;
    return request(url, {...options, headers});
}

cashierLoginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
        const result = await request("/auth/login", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({
                username: document.getElementById("cashier-username").value,
                password: document.getElementById("cashier-password").value
            })
        });
        cashierToken = result.token;
        cashierMessage.textContent = "Касира успішно авторизовано.";
    } catch (error) {
        cashierMessage.textContent = error.message;
    }
});

refundForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!cashierToken) {
        cashierMessage.textContent = "Спочатку увійдіть як касир.";
        return;
    }
    const ticketId = document.getElementById("refund-ticket-id").value;
    try {
        const result = await cashierRequest(`/tickets/${ticketId}/refund`, {method: "POST"});
        cashierMessage.textContent =
            `Квиток №${result.ticket_id} повернуто. Утримано: ${formatPrice(result.penalty)}; до повернення: ${formatPrice(result.refund_amount)}.`;
    } catch (error) {
        cashierMessage.textContent = error.message;
    }
});


dailyReportForm.addEventListener("submit", async (event) => {
    event.preventDefault();

    if (!cashierToken) {
        cashierMessage.textContent = "Спочатку увійдіть як касир.";
        return;
    }

    const reportDate = document.getElementById("report-date").value;

    try {
        const result = await cashierRequest(
            `/reports/daily?report_date=${encodeURIComponent(reportDate)}`
        );

        reportResult.textContent = [
            `Дата: ${result.date}`,
            `Продано квитків: ${result.tickets_sold}`,
            `Валова сума продажів: ${formatPrice(result.gross_sales)}`,
            `Активних квитків: ${result.active_tickets}`,
            `Повернень: ${result.refund_count}`,
            `Сума повернень: ${formatPrice(result.refund_amount)}`,
            `Утримані штрафи: ${formatPrice(result.refund_penalties)}`,
            `Чистий дохід: ${formatPrice(result.net_revenue)}`
        ].join("\n");

    } catch (error) {
        reportResult.textContent = error.message;
    }
});
