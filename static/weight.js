const dailyWeights = JSON.parse(document.getElementById("weights").textContent);
const weightChart = new Chart(document.getElementById("evolution"), {
  type: "line",
  data: {
    labels: dailyWeights.map(row => row.date.split("-").reverse().join("/")),
    datasets: [
      {label:"Peso (kg)",data:dailyWeights.map(row=>row.weight),pointRadius:3},
      {label:"Média móvel de 7 dias (kg)",data:dailyWeights.map(row=>row.moving),
       borderDash:[6,4],pointStyle:"triangle",pointRadius:4}
    ]
  },
  options: {
    maintainAspectRatio:false,animation:false, locale:"pt-BR", spanGaps:false,
    interaction:{intersect:false,mode:"index"},
    scales:{y:{title:{display:true,text:"kg"}},x:{ticks:{maxTicksLimit:8}}}
  }
});
function chartTheme() {
  const darkMode = document.documentElement.dataset.bsTheme === "dark";
  const colors = darkMode ? ["#7ae4d0","#a6baff"] : ["#0f766e","#254fab"];
  const ink = getComputedStyle(document.body).color;
  weightChart.data.datasets.forEach((set,i) => {
    set.backgroundColor = set.borderColor = colors[i];
  });
  weightChart.options.plugins.legend.labels.color = ink;
  for (const axis of Object.values(weightChart.options.scales)) {
    axis.ticks.color = axis.title.color = ink;
    axis.grid.color = darkMode ? "#33494e" : "#dfe8e8";
  }
  weightChart.update();
}
chartTheme();
new MutationObserver(chartTheme).observe(document.documentElement,{attributes:true,attributeFilter:["data-bs-theme"]});
