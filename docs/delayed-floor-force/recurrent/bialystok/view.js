const historyControl = document.querySelector('#history');
const scores = document.querySelector('#scores');
const leader = document.querySelector('#leader');

function showHistory(history) {
  scores.dataset.history = history;
  const error = scores.querySelector(`td[data-history="${history}"].lowest`);
  const method = error.closest('tr').querySelector('th').textContent;
  const condition = history === '0' ? 'With all eight readings' : 'With the latest 80 ms unavailable';
  leader.textContent = `${condition}, ${method} has the lowest mean error at ${error.textContent.trim()} N·s.`;
}

historyControl.addEventListener('change', event => {
  if (event.target.matches('input[name="history"]:checked')) showHistory(event.target.value);
});
showHistory(historyControl.querySelector(':checked').value);
historyControl.hidden = false;
