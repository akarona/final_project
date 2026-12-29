/* IMS 데이터 통신 파일
   - 서버로 열면(http): 품목·재고·부족 알림·구매 입고는 백엔드 API(/api/ims/...)를 부른다.
     주문과 입출고 이력은 아직 API가 없어서 샘플(ims_sample.js)을 보여준다.
   - 파일로 직접 열면(file): 서버가 없으므로 모두 샘플을 브라우저(localStorage)에 저장해 사용한다. */

const imsApi = (() => {
  const KEY = 'ims_sample_v4';

  // 화면에 보여줄 메시지와 HTTP 상태코드를 함께 담는 오류
  class ApiError extends Error {
    constructor(status, message) { super(message); this.status = status; }
  }

  /* ---------- 백엔드 호출 ---------- */
  const USE_API = location.protocol.startsWith('http');

  async function api(path, method = 'GET', body) {
    let res;
    try {
      res = await fetch(`/api${path}`, {
        method, credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: body && JSON.stringify(body),
      });
    } catch (e) {
      throw new ApiError(0, '서버에 연결할 수 없습니다.');
    }
    const data = await res.json().catch(() => null);
    if (!res.ok) {
      // 422 입력 오류는 detail이 글자가 아니라 목록으로 온다
      const detail = typeof data?.detail === 'string' ? data.detail : null;
      throw new ApiError(res.status, detail ?? (res.status === 422 ? '입력값을 확인해 주세요.' : '요청에 실패했습니다.'));
    }
    return data;
  }

  /* ---------- 날짜 ---------- */
  const ymd = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  const daysAgo = (n) => { const d = new Date(); d.setDate(d.getDate() - n); return ymd(d); };

  /* ---------- 재고 처리 규칙 ---------- */
  // 품목의 로트를 오래된 순서로 반환 (로트 코드가 날짜순이므로 코드로 정렬)
  const lotsOf = (db, itemIdx) => db.stocks
    .filter((s) => s.i_item_idx === itemIdx)
    .sort((a, b) => a.i_lot_cd.localeCompare(b.i_lot_cd));

  const availableOf = (db, itemIdx) => lotsOf(db, itemIdx).reduce((sum, s) => sum + s.i_on_hand - s.i_reserved, 0);

  // 입고: 새 로트를 만들고 이력을 남긴다
  function addInbound(db, date, itemIdx, qty, poIdx) {
    const day = date.replaceAll('-', '');
    const no = db.stocks.filter((s) => s.i_lot_cd.startsWith(day)).length + 1;
    const lot = `${day}-${String(no).padStart(3, '0')}`;
    db.stocks.push({ i_item_idx: itemIdx, i_lot_cd: lot, i_on_hand: qty, i_reserved: 0 });
    db.history.push({ date, type: 'IN', i_item_idx: itemIdx, i_lot_cd: lot, qty, s_po_idx: poIdx });
  }

  // 예약: 주문의 모든 품목이 충분할 때만 오래된 로트부터 i_reserved를 늘린다
  function reserveOrder(db, order) {
    if (order.lines.some((l) => availableOf(db, l.i_item_idx) < l.qty)) return false;
    order.lines.forEach((l) => {
      let need = l.qty;
      lotsOf(db, l.i_item_idx).forEach((s) => {
        const take = Math.min(need, s.i_on_hand - s.i_reserved);
        s.i_reserved += take;
        need -= take;
      });
    });
    order.reserved_yn = 'Y';
    return true;
  }

  // 출고: 예약된 수량을 오래된 로트부터 i_on_hand, i_reserved에서 함께 뺀다 (선입선출)
  function shipOrder(db, order, date) {
    const picks = [];
    order.lines.forEach((l) => {
      let need = l.qty;
      lotsOf(db, l.i_item_idx).forEach((s) => {
        const take = Math.min(need, s.i_reserved);
        if (!take) return;
        picks.push({ i_item_idx: l.i_item_idx, i_lot_cd: s.i_lot_cd, before: s.i_on_hand, qty: take, after: s.i_on_hand - take });
        s.i_on_hand -= take;
        s.i_reserved -= take;
        need -= take;
      });
      if (need > 0) throw new ApiError(409, '예약된 재고가 부족해서 출고할 수 없습니다.');
    });
    picks.forEach((p) => db.history.push({ date, type: 'OUT', i_item_idx: p.i_item_idx, i_lot_cd: p.i_lot_cd, qty: p.qty }));
    order.status = '출고완료';
    order.ship_date = date;
    order.picks = picks;
    return picks;
  }

  /* ---------- 샘플 데이터 ---------- */
  function makeSample() {
    const db = { items: [], stocks: [], orders: [], history: [] };

    IMS_SAMPLE.items.forEach(([i_item_idx, i_item_nm, i_unit, i_safety_qty]) => db.items.push({ i_item_idx, i_item_nm, i_unit, i_safety_qty }));
    const { inbound, orders } = IMS_SAMPLE;

    // 오래된 날짜부터 입고 → 주문 예약 → 출고 순서로 실제 규칙을 적용해 재고를 만든다
    for (let day = IMS_SAMPLE.days; day >= 0; day--) {
      inbound.forEach(([inDay, item, qty], i) => { if (inDay === day) addInbound(db, daysAgo(day), item, qty, 5001 + i); }); // 발주번호는 5001부터 차례로
      orders.filter((r) => r[1] === day).forEach(([c_order_idx, , customer, lines]) => {
        const order = {
          c_order_idx, customer, order_date: daysAgo(day), status: '출고대기', reserved_yn: 'N',
          lines: lines.map(([i_item_idx, qty]) => ({ i_item_idx, qty })),
        };
        reserveOrder(db, order);
        db.orders.push(order);
      });
      orders.filter((r) => r[4] === day).forEach(([no]) => shipOrder(db, db.orders.find((o) => o.c_order_idx === no), daysAgo(day)));
    }
    return db;
  }

  /* ---------- 저장소 ---------- */
  let memory = null; // localStorage를 쓸 수 없는 환경에서만 사용

  function load() {
    if (USE_API) return structuredClone(memory ??= makeSample()); // 주문·이력용. 저장된 옛 샘플을 쓰지 않는다
    try {
      const saved = localStorage.getItem(KEY);
      if (saved) return JSON.parse(saved);
    } catch (e) { /* 저장소를 못 쓰거나 내용이 깨졌으면 아래에서 새로 만든다 */ }
    if (memory) return structuredClone(memory);
    const db = makeSample();
    save(db);
    return db;
  }

  function save(db) {
    try { localStorage.setItem(KEY, JSON.stringify(db)); } catch (e) { memory = structuredClone(db); }
  }

  /* ---------- 조회 결과 만들기 ---------- */
  // 품목에 전체 로트 합계와 미달 여부를 붙인다. 미달 기준: 가용수량 < 안전재고
  function withTotals(db, item) {
    const lots = lotsOf(db, item.i_item_idx);
    const i_on_hand = lots.reduce((sum, s) => sum + s.i_on_hand, 0);
    const i_reserved = lots.reduce((sum, s) => sum + s.i_reserved, 0);
    const available_qty = i_on_hand - i_reserved;
    return { ...item, i_on_hand, i_reserved, available_qty, low_yn: available_qty < item.i_safety_qty ? 'Y' : 'N' };
  }

  function checkInput(data) {
    const i_item_nm = String(data.i_item_nm ?? '').trim();
    const i_safety_qty = Number(data.i_safety_qty);
    if (!i_item_nm) throw new ApiError(422, '품목명을 입력해 주세요.');
    if (!['EA', 'BOX', 'KG'].includes(data.i_unit)) throw new ApiError(422, '단위를 선택해 주세요.');
    if (String(data.i_safety_qty ?? '').trim() === '' || !Number.isInteger(i_safety_qty) || i_safety_qty < 0) {
      throw new ApiError(422, '안전재고는 0 이상의 정수로 입력해 주세요.');
    }
    return { i_item_nm, i_unit: data.i_unit, i_safety_qty };
  }

  function checkItem(db, data, selfIdx) {
    const item = checkInput(data);
    if (db.items.some((i) => i.i_item_idx !== selfIdx && i.i_item_nm.toLowerCase() === item.i_item_nm.toLowerCase())) {
      throw new ApiError(409, '이미 등록된 품목명입니다.');
    }
    return item;
  }

  /* ---------- 화면에서 부르는 함수 ---------- */
  return {
    // GET /api/ims/items
    async getItems() {
      if (USE_API) return api('/ims/items');
      const db = load();
      return db.items.map((i) => withTotals(db, i));
    },

    // POST /api/ims/items
    async createItem(data) {
      if (USE_API) return api('/ims/items', 'POST', checkInput(data));
      const db = load();
      const item = { i_item_idx: Math.max(100, ...db.items.map((i) => i.i_item_idx)) + 1, ...checkItem(db, data) };
      db.items.push(item);
      save(db);
      return item;
    },

    // PATCH /api/ims/items/{i_item_idx}
    async updateItem(itemIdx, data) {
      if (USE_API) return api(`/ims/items/${itemIdx}`, 'PATCH', checkInput(data));
      const db = load();
      const item = db.items.find((i) => i.i_item_idx === itemIdx);
      if (!item) throw new ApiError(404, '품목을 찾을 수 없습니다.');
      Object.assign(item, checkItem(db, data, itemIdx));
      save(db);
      return item;
    },

    // GET /api/ims/stocks (수량이 남은 로트만)
    async getStocks() {
      if (USE_API) return api('/ims/stocks');
      const db = load();
      return db.items.flatMap((i) => lotsOf(db, i.i_item_idx))
        .filter((s) => s.i_on_hand > 0)
        .map((s) => ({ ...s, available_qty: s.i_on_hand - s.i_reserved }));
    },

    // GET /api/ims/stocks/alerts
    async getAlerts() {
      if (USE_API) return api('/ims/stocks/alerts');
      const db = load();
      return db.items.map((i) => withTotals(db, i)).filter((i) => i.low_yn === 'Y');
    },

    // GET /api/ims/inbounds (최근 순). days: 오늘을 포함한 최근 며칠. 없으면 전체 기간
    async getInbounds(days) {
      const from = days ? daysAgo(days - 1) : '';
      if (USE_API) return api(`/ims/inbounds${from && `?date_from=${from}`}`);
      const db = load();
      return db.history.map((h, i) => ({ ...h, i_log_idx: i + 1 })).filter((h) => h.type === 'IN' && h.date >= from).reverse().map((h) => {
        const { i_item_nm, i_unit } = db.items.find((i) => i.i_item_idx === h.i_item_idx);
        const { i_on_hand } = db.stocks.find((s) => s.i_item_idx === h.i_item_idx && s.i_lot_cd === h.i_lot_cd);
        return { i_log_idx: h.i_log_idx, i_log_regi_dt: h.date, i_log_regi_id: 'sample', s_po_idx: h.s_po_idx,
          i_item_idx: h.i_item_idx, i_item_nm, i_unit, i_lot_cd: h.i_lot_cd, i_log_qty: h.qty, i_on_hand };
      });
    },

    // 로그인한 직원 이름과 품목 관리(2001)에서 쓸 수 있는 기능. 권한 판정은 HRM이 한다
    async getMe() {
      if (!USE_API) return { name: '샘플 사용자', itemFuncs: ['VIEW', 'CREATE', 'UPDATE'] };
      const [me, menus] = await Promise.all([api('/auth/me'), api('/hrm/perm/menus')]);
      const all = (nodes) => nodes.flatMap((n) => [n, ...all(n.children)]);
      return { name: me.h_user_nm, itemFuncs: all(menus).find((n) => n.h_menu_cd === 2001)?.funcs ?? [] };
    },

    // CRM 주문 조회 (설계도의 ims_ext_client Mock에 해당. 주소는 아직 정해지지 않음)
    async getOrders() {
      return load().orders;
    },

    // 출고 대기 주문이 어느 로트에서 빠질지 미리 계산한다. 저장하지 않는다.
    // 실제 출고(POST /api/ims/stocks/outbound)는 CRM이 백엔드로 요청하므로 IMS 화면에는 없다.
    async previewOutbound(orderIdx) {
      const db = load();
      const order = db.orders.find((o) => o.c_order_idx === orderIdx);
      if (!order || order.status !== '출고대기' || order.reserved_yn !== 'Y') return [];
      return shipOrder(db, order, daysAgo(0));
    },

    // 메인화면의 최근 입출고와 차트용 이력 (아직 샘플)
    async getHistory() {
      return load().history;
    },

    // 샘플 데이터를 처음 상태로 되돌린다
    async resetSample() {
      save(makeSample());
    },

    USE_API,
    daysAgo,
  };
})();
