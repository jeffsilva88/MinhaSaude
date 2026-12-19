const readings = JSON.parse(document.getElementById("glucose-data").textContent);
const glucoseChart = new Chart(document.getElementById("glucose-chart"), {
  type: "line",
  data: {
    labels: readings.map(row => row.date.split("-").reverse().join("/")),
    datasets: [{label: "Glicemia (mg/dL)", data: readings.map(row => row.value),
      pointRadius: 4, spanGaps: false}]
  },
  options: {
    animation: false, maintainAspectRatio: false, locale: "pt-BR",
    scales: {y:{title:{display:true,text:"mg/dL"}},x:{ticks:{maxTicksLimit:8}}}
  }
});
function applyGlucoseTheme() {
  const dark = document.documentElement.dataset.bsTheme === "dark";
  const ink = getComputedStyle(document.body).color;
  const line = glucoseChart.data.datasets[0];
  line.borderColor = line.backgroundColor = dark ? "#7ae4d0" : "#0f766e";
  glucoseChart.options.plugins.legend.labels.color = ink;
  for (const axis of Object.values(glucoseChart.options.scales)) {
    axis.ticks.color = axis.title.color = ink;
    axis.grid.color = dark ? "#33494e" : "#dfe8e8";
  }
  glucoseChart.update();
}
applyGlucoseTheme();
new MutationObserver(applyGlucoseTheme).observe(document.documentElement,{attributes:true,attributeFilter:["data-bs-theme"]});
