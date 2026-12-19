const readings = JSON.parse(document.getElementById("pressure-data").textContent);
const pressureChart = new Chart(document.getElementById("pressure-chart"), {
  type: "line",
  data: {
    labels: readings.map(row => row.date.split("-").reverse().join("/")),
    datasets: [{label: "Sistólica (mmHg)", data: readings.map(row => row.systolic),
      pointRadius: 4, spanGaps: false}, {label:"Diastólica (mmHg)", data:readings.map(row=>row.diastolic),borderDash:[6,4],pointStyle:"triangle",pointRadius:5,spanGaps:false}]
  },
  options: {
    animation: false, maintainAspectRatio: false, locale: "pt-BR",
    scales: {y:{title:{display:true,text:"mmHg"}},x:{ticks:{maxTicksLimit:8}}}
  }
});
function applyPressureTheme() {
  const dark = document.documentElement.dataset.bsTheme === "dark";
  const ink = getComputedStyle(document.body).color;
  const line = pressureChart.data.datasets[0];
  line.borderColor = line.backgroundColor = dark ? "#7ae4d0" : "#0f766e";
  const bottom = pressureChart.data.datasets[1];
  bottom.borderColor = bottom.backgroundColor = dark ? "#a6baff" : "#254fab";
  pressureChart.options.plugins.legend.labels.color = ink;
  for (const axis of Object.values(pressureChart.options.scales)) {
    axis.ticks.color = axis.title.color = ink;
    axis.grid.color = dark ? "#33494e" : "#dfe8e8";
  }
  pressureChart.update();
}
applyPressureTheme();
new MutationObserver(applyPressureTheme).observe(document.documentElement,{attributes:true,attributeFilter:["data-bs-theme"]});
