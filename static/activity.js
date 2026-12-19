const readings = JSON.parse(document.getElementById("activity-data").textContent);
const activityChart = new Chart(document.getElementById("activity-chart"), {
  type: "bar",
  data: {
    labels: readings.map(row => row.label),
    datasets: [{label: "Duração (min)", data: readings.map(row => row.minutes),
      borderRadius: 6, maxBarThickness: 60}]
  },
  options: {
    animation: false, maintainAspectRatio: false, locale: "pt-BR",
    scales: {y:{title:{display:true,text:"min"}},x:{ticks:{maxTicksLimit:8}}}
  }
});
function applyActivityTheme() {
  const dark = document.documentElement.dataset.bsTheme === "dark";
  const ink = getComputedStyle(document.body).color;
  const line = activityChart.data.datasets[0];
  line.borderColor = line.backgroundColor = dark ? "#7ae4d0" : "#0f766e";
  activityChart.options.plugins.legend.labels.color = ink;
  for (const axis of Object.values( activityChart.options.scales)) {
    axis.ticks.color = axis.title.color = ink;
    axis.grid.color = dark ? "#33494e" : "#dfe8e8";
  }
  activityChart.update();
}
applyActivityTheme();
new MutationObserver(applyActivityTheme).observe(document.documentElement,{attributes:true,attributeFilter:["data-bs-theme"]});
