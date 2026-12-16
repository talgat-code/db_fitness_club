const form = document.getElementById("filters");
const content = document.getElementById("content");
const errorBox = document.getElementById("error");
const number = new Intl.NumberFormat("ru-RU", { maximumFractionDigits: 0 });
const money = (value) => number.format(value) + " ₸";
const charts = {};

const BAR_COLOR = "#161616";
const BAR_HOVER_COLOR = "#e0b900";
const TEXT_COLOR = "#111111";
const MUTED_COLOR = "#666a70";
const GRID_COLOR = "#e6e6e3";
const AXIS_COLOR = "#b8c0ca";

Chart.defaults.font.family = "Golos Text, Segoe UI, Arial, sans-serif";
Chart.defaults.font.size = 13;
Chart.defaults.color = MUTED_COLOR;
Chart.defaults.animation = false;

const valueLabels = {
  id: "valueLabels",
  afterDatasetsDraw(chart) {
    const { ctx } = chart;
    const horizontal = chart.options.indexAxis === "y";
    ctx.save();
    ctx.fillStyle = TEXT_COLOR;
    ctx.font = "600 13px Golos Text, Segoe UI, Arial, sans-serif";
    ctx.textAlign = horizontal ? "left" : "center";
    ctx.textBaseline = horizontal ? "middle" : "bottom";
    chart.getDatasetMeta(0).data.forEach((bar, i) => {
      const text = number.format(chart.data.datasets[0].data[i]);
      ctx.fillText(text, horizontal ? bar.x + 6 : bar.x, horizontal ? bar.y : bar.y - 4);
    });
    ctx.restore();
  },
};

function drawChart(id, rows, { horizontal = false, isMoney = true, names = {} } = {}) {
  const canvas = document.getElementById(id);
  canvas.hidden = rows.length === 0;
  canvas.nextElementSibling.hidden = rows.length > 0;
  charts[id]?.destroy();
  delete charts[id];
  if (!rows.length) return;

  const valueAxis = {
    beginAtZero: true,
    grace: "12%",
    border: { display: false },
    grid: { color: GRID_COLOR },
    ticks: { precision: 0, maxTicksLimit: 5, callback: (v) => number.format(v) },
  };
  const labelAxis = { grid: { display: false }, border: { color: AXIS_COLOR } };

  charts[id] = new Chart(canvas, {
    type: "bar",
    data: {
      labels: rows.map((r) => names[r.label] ?? r.label),
      datasets: [
        {
          data: rows.map((r) => (isMoney ? r.value / 1000 : r.value)),
          backgroundColor: BAR_COLOR,
          hoverBackgroundColor: BAR_HOVER_COLOR,
          maxBarThickness: horizontal ? 24 : 56,
          borderRadius: 2,
        },
      ],
    },
    options: {
      indexAxis: horizontal ? "y" : "x",
      maintainAspectRatio: false,
      layout: { padding: { right: horizontal ? 24 : 0 } },
      scales: horizontal ? { x: valueAxis, y: labelAxis } : { x: labelAxis, y: valueAxis },
      plugins: {
        legend: { display: false },
        tooltip: {
          displayColors: false,
          callbacks: {
            label: (item) =>
              isMoney ? money(rows[item.dataIndex].value) : "Записей: " + rows[item.dataIndex].value,
          },
        },
      },
    },
    plugins: [valueLabels],
  });
}

const TRAINER_COLUMNS = [
  "full_name",
  "sessions_count",
  "clients_count",
  "bookings_count",
  "visits",
  "missed",
];

function fillTrainers(rows) {
  const body = document.getElementById("trainers");
  body.replaceChildren();
  if (!rows.length) {
    const cell = body.insertRow().insertCell();
    cell.colSpan = TRAINER_COLUMNS.length;
    cell.className = "muted";
    cell.textContent = "Нет записей за выбранный период";
  }
  for (const trainer of rows) {
    const row = body.insertRow();
    for (const column of TRAINER_COLUMNS) {
      const cell = row.insertCell();
      cell.textContent = trainer[column];
      if (column !== "full_name") cell.className = "num";
    }
  }
}

let lastRequest = 0;

async function load() {
  const request = ++lastRequest;
  content.classList.add("loading");
  try {
    const query = new URLSearchParams(new FormData(form));
    const response = await fetch(content.dataset.url + "?" + query, { cache: "no-store" });
    if (response.redirected) {
      location.reload();
      return;
    }
    const data = await response.json();
    if (request !== lastRequest) return;
    if (!response.ok) throw new Error(data.error);
    for (const item of document.querySelectorAll("[data-kpi]")) {
      const value = data.kpi[item.dataset.kpi];
      item.textContent = item.dataset.kpi === "revenue" ? money(value) : number.format(value);
    }
    drawChart("months", data.months);
    drawChart("classes", data.classes, { horizontal: true, isMoney: false });
    drawChart("statuses", data.statuses, { horizontal: true, isMoney: false, names: STATUS });
    fillTrainers(data.trainers);
    for (const item of document.querySelectorAll("[data-sql]")) {
      item.textContent = data.sql[item.dataset.sql];
    }
    document.getElementById("updated").textContent = "Обновлено в " + data.updated;
    errorBox.hidden = true;
    content.classList.remove("loading");
  } catch (error) {
    if (request !== lastRequest) return;
    const reason = error instanceof TypeError ? "Нет связи с приложением." : error.message;
    errorBox.textContent = reason + " Данные ниже не обновлены.";
    errorBox.hidden = false;
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  load();
});
form.addEventListener("change", load);
document.getElementById("reset").addEventListener("click", () => {
  form.reset();
  load();
});
document.fonts.ready.then(load);
