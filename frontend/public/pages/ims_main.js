/* IMS 메인화면: 재고 상태, 출고 현황, 최근 입출고, 일별 차트, 미달 품목 */
renderLayout('main');

// 도넛 차트. parts: [이름, 값, 색]
function donut(parts, unit) {
  const total = parts.reduce((sum, p) => sum + p[1], 0);
  const R = 56, L = 2 * Math.PI * R;
  const gap = parts.filter((p) => p[1]).length > 1 ? 3 : 0; // 조각 사이 간격
  let off = 0, arcs = '';
  parts.forEach(([name, value, color]) => {
    if (!value) return;
    const len = L * value / total;
    arcs += `<circle cx="75" cy="75" r="${R}" fill="none" stroke="${color}" stroke-width="22" stroke-dasharray="${len - gap} ${L - len + gap}" stroke-dashoffset="${-off}" transform="rotate(-90 75 75)"><title>${name} ${value}건</title></circle>`;
    off += len;
  });
  return `<svg viewBox="0 0 150 150" role="img" aria-label="${parts.map((p) => `${p[0]} ${p[1]}`).join(', ')}">${arcs}
    <text x="75" y="78" text-anchor="middle" style="font-size:24px;font-weight:700;fill:var(--text)">${total}</text>
    <text x="75" y="95" text-anchor="middle" style="font-size:11px;fill:var(--sub)">${unit}</text></svg>
    <div class="legend">${parts.map(([name, value, color]) => `<span><i style="background:${color}"></i>${name} <b>${value}</b></span>`).join('')}</div>`;
}

// 날짜별 입고, 출고 합계
function dailySum(history, days) {
  return Array.from({ length: days }, (_, i) => {
    const date = imsApi.daysAgo(days - 1 - i);
    const sum = (type) => history.filter((h) => h.date === date && h.type === type).reduce((s, h) => s + h.qty, 0);
    return { date, in: sum('IN'), out: sum('OUT') };
  });
}

function drawChart(history, days) {
  const data = dailySum(history, days);
  const W = 640, H = 230, left = 34, bottom = 24, top = 10;
  const h = H - top - bottom, step = (W - left) / days;
  const top20 = Math.max(20, Math.ceil(Math.max(...data.map((d) => Math.max(d.in, d.out))) / 20) * 20);
  const y = (v) => top + h - h * v / top20;
  const bw = Math.min(16, step * 0.32);

  let svg = '';
  for (let i = 0; i <= 4; i++) {
    const v = top20 * i / 4;
    svg += `<line x1="${left}" x2="${W}" y1="${y(v)}" y2="${y(v)}" stroke="var(--line)"/><text x="${left - 6}" y="${y(v) + 3}" text-anchor="end">${v}</text>`;
  }
  data.forEach((d, i) => {
    const cx = left + step * (i + 0.5);
    // 윗부분만 둥근 막대
    const bar = (v, x, color) => {
      if (!v) return '';
      const r = Math.min(4, y(0) - y(v));
      return `<path d="M${x} ${y(0)}V${y(v) + r}q0 ${-r} ${r} ${-r}h${bw - 2 * r}q${r} 0 ${r} ${r}V${y(0)}z" fill="${color}"/>`;
    };
    svg += `<g class="col" tabindex="0" data-i="${i}" aria-label="${d.date} 입고 ${d.in}, 출고 ${d.out}"><rect class="hit" x="${left + step * i}" y="${top}" width="${step}" height="${h}" fill="transparent"/>
      ${bar(d.in, cx - bw - 1, 'var(--teal)')}${bar(d.out, cx + 1, 'var(--orange)')}
      <text x="${cx}" y="${H - 8}" text-anchor="middle">${d.date.slice(5)}</text></g>`;
  });
  $('chart').innerHTML = `<svg viewBox="0 0 ${W} ${H}" role="group" aria-label="일별 입고 출고 막대그래프">${svg}</svg><div class="tip" hidden></div>`;

  // 막대에 마우스를 올리거나 키보드로 이동하면 값을 보여준다
  const tip = $('chart').querySelector('.tip');
  $('chart').querySelectorAll('.col').forEach((g) => {
    const d = data[g.dataset.i];
    const show = () => {
      tip.innerHTML = `${d.date}<br>입고 <b>${num(d.in)}</b> · 출고 <b>${num(d.out)}</b>`;
      tip.style.left = `${Math.min(86, Math.max(14, (left + step * (Number(g.dataset.i) + 0.5)) / W * 100))}%`;
      tip.hidden = false;
    };
    g.onmouseenter = g.onfocus = show;
    g.onmouseleave = g.onblur = () => { tip.hidden = true; };
  });

  const total = (key) => num(data.reduce((s, d) => s + d[key], 0));
  $('sum').innerHTML = `<span><b>${total('in')}</b> <small>입고</small></span><span><b>${total('out')}</b> <small>출고</small></span>`;
  $('chartTable').innerHTML = `<table><thead><tr><th>날짜</th><th class="q">입고</th><th class="q">출고</th></tr></thead><tbody>${
    data.map((d) => `<tr><td>${d.date}</td><td class="q">${num(d.in)}</td><td class="q">${num(d.out)}</td></tr>`).join('')}</tbody></table>`;
}

async function init() {
  const [items, alerts, orders, history] = await Promise.all([imsApi.getItems(), imsApi.getAlerts(), imsApi.getOrders(), imsApi.getHistory()]);
  const byId = new Map(items.map((i) => [i.i_item_idx, i]));

  $('stockDonut').innerHTML = donut([['정상', items.length - alerts.length, 'var(--teal)'], ['⚠ 미달', alerts.length, 'var(--bad)']], '품목');
  const wait = orders.filter((o) => o.status === '출고대기');
  const ready = wait.filter((o) => o.reserved_yn === 'Y').length;
  $('orderDonut').innerHTML = donut([['출고 대기', ready, 'var(--blue)'], ['⚠ 재고 부족', wait.length - ready, 'var(--bad)'], ['출고 완료', orders.length - wait.length, 'var(--teal)']], '주문');

  // 최근 4건
  const recent = (type) => history.filter((h) => h.type === type).slice(-4).reverse().map((h) => {
    const item = byId.get(h.i_item_idx);
    return `<div class="li"><span>${esc(item.i_item_nm)}<small>${h.date} · ${h.i_lot_cd}</small></span><b>${num(h.qty)} ${item.i_unit}</b></div>`;
  }).join('') || '<p class="none">내역이 없습니다.</p>';
  $('recentIn').innerHTML = recent('IN');
  $('recentOut').innerHTML = recent('OUT');

  // 부족 수량이 많은 순서로 표시
  $('lowCnt').innerHTML = `<span class="tag bad">${alerts.length}건</span>`;
  $('lowRows').innerHTML = alerts.sort((a, b) => (b.i_safety_qty - b.available_qty) - (a.i_safety_qty - a.available_qty)).slice(0, 8).map((i) => `
    <tr><td><b>${esc(i.i_item_nm)}</b><br><small style="color:var(--sub)">${i.i_item_idx} · ${i.i_unit}</small></td>
    <td class="q">${num(i.i_safety_qty)}</td><td class="q">${num(i.available_qty)}</td><td class="q"><span class="tag bad">−${num(i.i_safety_qty - i.available_qty)}</span></td></tr>`).join('')
    || '<tr><td colspan="4" class="none">미달 품목이 없습니다.</td></tr>';

  drawChart(history, 14);
  $('range').onclick = (e) => {
    if (!e.target.dataset.d) return;
    $('range').querySelectorAll('button').forEach((b) => b.classList.toggle('on', b === e.target));
    drawChart(history, Number(e.target.dataset.d));
  };
}
init();
