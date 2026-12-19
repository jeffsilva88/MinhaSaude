const readings = JSON.parse(document.getElementById("water-data").textContent);
const waterChart = new Chart(document.getElementById("water-chart"), {
  type: "bar",
  data: {
    labels: readings.map(row => row.label),
    datasets: [{label: "Água (mL)", data: readings.map(row => row.volume),
      borderRadius: 6, maxBarThickness: 60}]
  },
  options: {
    animation: false, maintainAspectRatio: false, locale: "pt-BR",
    scales: {y:{title:{display:true,text:"mL"}},x:{ticks:{maxTicksLimit:8}}}
  }
});
function applyWaterTheme() {
  const dark = document.documentElement.dataset.bsTheme === "dark";
  const ink = getComputedStyle(document.body).color;
  const line = waterChart.data.datasets[0];
  line.borderColor = line.backgroundColor = dark ? "#7ae4d0" : "#0f766e";
  waterChart.options.plugins.legend.labels.color = ink;
  for (const axis of Object.values(waterChart.options.scales)) {
    axis.ticks.color = axis.title.color = ink;
    axis.grid.color = dark ? "#33494e" : "#dfe8e8";
  }
  waterChart.update();
}
applyWaterTheme();
new MutationObserver(applyWaterTheme).observe(document.documentElement,{attributes:true,attributeFilter:["data-bs-theme"]});
