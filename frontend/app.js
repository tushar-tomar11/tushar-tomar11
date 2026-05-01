const out = document.getElementById('out');
async function health(){
  const base = document.getElementById('base').value;
  const r = await fetch(base + '/health');
  out.textContent = JSON.stringify(await r.json(), null, 2);
}
